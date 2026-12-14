"""Local web page for the JFET analyzer. Run: python src/web.py"""
import base64
import io

from flask import Flask, render_template, request

from ac_analysis import common_source_gain
from plots import transfer_figure
from self_bias import compare, round_up, solve_self_bias

app = Flask(__name__)

# key, label, unit, starting value
JFET_FIELDS = [
    ("vdd", "VDD", "V", "15"),
    ("rd", "RD", "kΩ", "2"),
    ("rs", "RS", "kΩ", "1"),
    ("idss", "IDSS", "mA", "8"),
    ("vp", "VP", "V", "-4"),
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
    figure = transfer_figure(idss, vp, "N-channel JFET self-bias", q, rs)
    return {"q": q, "ac": common_source_gain(q, idss, vp, rd, rs), "vp": vp, "checks": checks, "min_vdd": round_up(q["min_vdd"]),
            "plot": to_data_url(figure)}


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


@app.get("/")
def jfet():
    return show("jfet.html", JFET_FIELDS, analyze_jfet)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
