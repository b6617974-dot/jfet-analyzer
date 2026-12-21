"""Local web page for the FET Q-point analyzer (Lab 06) and the Lab 05 pages. Run: python src/web.py"""
import base64
import io

from flask import Flask, abort, render_template, request

from ac_analysis import common_source_gain
from fet_bias import CASES, DIVIDER, E_MOSFET, FEEDBACK, FIXED, SELF, curve_for, solve_case
from jfet_model import curve_points
from mosfet_bias import mosfet_curve_points, solve_divider_bias
from plots import bias_figure, load_line_figure, transfer_figure
from self_bias import compare, round_up, solve_self_bias

# Vercel serves public/ from its CDN; Flask serves the same folder locally.
app = Flask(__name__, static_folder="../public/static", static_url_path="/static")

# key, label, unit, starting value
JFET_FIELDS = [
    ("vdd", "VDD", "V", "15"),
    ("rd", "RD", "kΩ", "2"),
    ("rs", "RS", "kΩ", "1"),
    ("idss", "IDSS", "mA", "8"),
    ("vp", "VP", "V", "-4"),
]
MOSFET_FIELDS = [
    ("vdd", "VDD", "V", "12"),
    ("r1", "R1", "kΩ", "1000"),
    ("r2", "R2", "kΩ", "1000"),
    ("rd", "RD", "kΩ", "2"),
    ("rs", "RS", "kΩ", "1"),
    ("k", "K", "mA/V²", "0.5"),
    ("vth", "VTH", "V", "2"),
]
ANSWER_FIELDS = [("my_id", "ID", "mA"), ("my_vgs", "VGS", "V"), ("my_vds", "VDS", "V")]


def read_number(form, key, label):
    try:
        return float(form.get(key, ""))
    except ValueError:
        raise ValueError(f"{label} must be a number") from None


def to_data_url(figure):
    buffer = io.BytesIO()
    figure.savefig(buffer, format="png", dpi=130, bbox_inches="tight")
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()


def analyze_jfet(form):
    vdd, rd, rs, idss, vp = (read_number(form, key, label) for key, label, _, _ in JFET_FIELDS)
    q = solve_self_bias(vdd, rd, rs, idss, vp)
    checks = [
        {"name": name, "unit": unit, **compare(name, read_number(form, key, f"My {name}"), q)}
        for key, name, unit in ANSWER_FIELDS
        if form.get(key, "").strip()
    ]
    figure = transfer_figure(curve_points(idss, vp), "N-channel JFET self-bias", q, rs=rs)
    return {"q": q, "ac": common_source_gain(q, idss, vp, rd, rs), "vp": vp, "checks": checks, "min_vdd": round_up(q["min_vdd"]),
            "plot": to_data_url(figure)}


def analyze_mosfet(form):
    vdd, r1, r2, rd, rs, k, vth = (
        read_number(form, key, label) for key, label, _, _ in MOSFET_FIELDS)
    q = solve_divider_bias(vdd, r1, r2, rd, rs, k, vth)
    figure = transfer_figure(mosfet_curve_points(k, vth, q["vg"]),
                             "N-channel MOSFET voltage-divider bias", q, q["vg"], rs)
    return {"q": q, "vth": vth, "plot": to_data_url(figure)}


def show(template, fields, analyze):
    """Analyze the query, or the starting values on a first visit, and render the page."""
    form = request.args if request.args else {key: value for key, _, _, value in fields}
    result = error = None
    try:
        result = analyze(form)
    except ValueError as problem:
        error = str(problem)
    page = render_template(template, fields=fields, answers=ANSWER_FIELDS, form=form,
                           result=result, error=error)
    return page, 400 if error else 200


# key: label, unit
CASE_FIELDS = {
    "vdd": ("VDD", "V"), "vgg": ("VGG", "V"), "r1": ("R1", "kΩ"), "r2": ("R2", "kΩ"),
    "rd": ("RD", "kΩ"), "rs": ("RS", "kΩ"), "idss": ("IDSS", "mA"), "vp": ("VP", "V"),
    "k": ("K", "mA/V²"), "vt": ("VT", "V"),
}


def labels_for(q, values):
    """Return the bias-line and load-line equations with the numbers filled in."""
    vb, rb = q["vb"], q["rb"]
    symbols, numbers = {
        FIXED: ("VGG", f"{vb:g} V"),
        SELF: ("−ID × RS", f"−{rb:g} × ID"),
        DIVIDER: ("VG − ID × RS", f"{vb:g} − {rb:g} × ID"),
        FEEDBACK: ("VD = VDD − ID × RD", f"{vb:g} − {rb:g} × ID"),
    }[q["bias"]]
    return {
        "bias": symbols, "bias_numbers": numbers,
        "load": "VDD − ID × (RD + RS)" if "rs" in values else "VDD − ID × RD",
        "load_numbers": f"{q['vdd']:g} − {q['r_load']:g} × ID",
    }


def previous_result(case, form, values):
    """Solve the values of the last calculation, or return None when there is nothing to compare."""
    try:
        old = {key: read_number(form, f"was_{key}", key) for key in values}
        return (old, solve_case(case, old)) if old != values else None
    except ValueError:
        return None


def analyze_case(case, form):
    values = {key: read_number(form, key, CASE_FIELDS[key][0]) for key in CASES[case][2]}
    q = solve_case(case, values)
    text = labels_for(q, values)
    changes, old_points, old_q = [], None, None
    previous = previous_result(case, form, values)
    if previous:
        old, old_q = previous
        old_points = curve_for(old_q)
        changes = [(*CASE_FIELDS[key], old[key], values[key])
                   for key in values if old[key] != values[key]]
    return {
        "q": q, "values": values, "text": text, "changes": changes, "before": old_q,
        "transfer_plot": to_data_url(
            bias_figure(curve_for(q), q, f"VGS = {text['bias_numbers']}", old_points, old_q)),
        "load_plot": to_data_url(load_line_figure(q, f"VDS = {text['load_numbers']}", old_q)),
    }


@app.get("/")
def q_point():
    case = request.args.get("case", "EE02")
    if case not in CASES:
        abort(404)
    device, bias, defaults = CASES[case]
    fields = [(key, *CASE_FIELDS[key], f"{value:g}") for key, value in defaults.items()]
    chosen = any(key in request.args for key in defaults)
    form = request.args if chosen else {key: value for key, _, _, value in fields}
    result = error = None
    try:
        result = analyze_case(case, form)
    except ValueError as problem:
        error = str(problem)
    # After an error keep comparing with the last calculation that worked.
    last = {key: form.get(key if result else f"was_{key}", "") for key in defaults}
    page = render_template("qpoint.html", case=case, cases=CASES, device=device, bias=bias,
                           fields=fields, form=form, last=last, result=result, error=error,
                           is_emosfet=device == E_MOSFET)
    return page, 400 if error else 200


@app.get("/jfet")
def jfet():
    return show("jfet.html", JFET_FIELDS, analyze_jfet)


@app.get("/mosfet")
def mosfet():
    return show("mosfet.html", MOSFET_FIELDS, analyze_mosfet)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5055)
