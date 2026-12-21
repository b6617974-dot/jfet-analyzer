"""Transfer-curve figure shared by the CLI and the web page."""
from matplotlib.figure import Figure


def transfer_figure(points, title, q=None, vg=0, rs=0):
    """Plot (VGS, ID) points, plus the bias line VGS = VG - ID*RS and Q when q is given."""
    vgs, current = zip(*points)
    top = max(current) * 1.1
    fig = Figure(figsize=(8, 4.6))
    ax = fig.subplots()
    ax.plot(vgs, current, color="#008573", linewidth=2.5, label="Transfer curve")
    if q:
        line = f"VGS = {vg:g} - ID x RS" if vg else "VGS = -ID x RS"
        ax.plot([vg, vg - top * rs], [0, top], color="#d0683f", linewidth=2, linestyle="--",
                label=f"Bias line: {line}")
        ax.plot(q["vgs"], q["id_ma"], "o", color="#142b29", markersize=9, clip_on=False,
                markeredgecolor="white", markeredgewidth=2, linestyle="none", zorder=5,
                label=f"Q: {q['vgs']:.3f} V, {q['id_ma']:.3f} mA [{q['status']}]")
        ax.legend(loc="upper left", frameon=False)
    margin = 0.05 * (max(vgs) - min(vgs))
    ax.set_title(title)
    ax.set_xlabel("VGS (V)")
    ax.set_ylabel("ID (mA)")
    ax.set_xlim(min(vgs) - margin, max(vgs) + margin)
    ax.set_ylim(0, top)
    ax.grid(color="#dbe6df")
    ax.spines[["top", "right"]].set_visible(False)
    return fig


INK, TEAL, ORANGE, BLUE, GRAY = "#142b29", "#008573", "#d0683f", "#3c6ea8", "#8a9a94"


def _q_point_axes(title, xlabel):
    fig = Figure(figsize=(8, 4.6))
    ax = fig.subplots()
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel("ID (mA)")
    ax.grid(color="#dbe6df")
    ax.spines[["top", "right"]].set_visible(False)
    return fig, ax


def _draw_q(ax, q, x, before):
    if before:
        ax.plot(before[x], before["id_ma"], "o", color=GRAY, markersize=8, clip_on=False,
                linestyle="none", zorder=4,
                label=f"Previous Q: {before[x]:.3f} V, {before['id_ma']:.3f} mA")
    ax.plot(q[x], q["id_ma"], "o", color=INK, markersize=9, clip_on=False,
            markeredgecolor="white", markeredgewidth=2, linestyle="none", zorder=5,
            label=f"Q: {q[x]:.3f} V, {q['id_ma']:.3f} mA [{q['status']}]")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.14), ncols=2, frameon=False)


def bias_figure(points, q, bias_label, before_points=None, before=None):
    """Transfer curve and bias line VGS = VB - ID*RB, crossing at Q."""
    fig, ax = _q_point_axes("Transfer curve and bias line", "VGS (V)")
    vgs, current = zip(*points)
    top = max(max(current), q["id_ma"], 1e-6) * 1.1
    if before:
        ax.plot(*zip(*before_points), color=GRAY, linewidth=1.2)
        ax.plot([before["vb"], before["vb"] - top * before["rb"]], [0, top], color=GRAY,
                linewidth=1.2, linestyle="--")
        top = max(top, before["id_ma"] * 1.1)
    ax.plot(vgs, current, color=TEAL, linewidth=2.5, label="Transfer curve")
    ax.plot([q["vb"], q["vb"] - top * q["rb"]], [0, top], color=ORANGE, linewidth=2,
            linestyle="--", label=f"Bias line: {bias_label}")
    _draw_q(ax, q, "vgs", before)
    seen = [*vgs, before["vgs"]] if before else vgs
    margin = 0.05 * (max(seen) - min(seen))
    ax.set_xlim(min(seen) - margin, max(seen) + margin)
    ax.set_ylim(0, top)
    return fig


def load_line_figure(q, load_label, before=None):
    """DC drain load line VDS = VDD - ID*(RD + RS) with Q on it."""
    fig, ax = _q_point_axes("DC drain load line", "VDS (V)")
    shown = [q, before] if before else [q]
    # With no resistance the line is vertical, so its height comes from Q instead.
    top = 1.1 * max([p["id_ma"] for p in shown] + [1e-6]
                    + [p["vdd"] / p["r_load"] for p in shown if p["r_load"] > 0])
    if before:
        ax.plot([before["vdd"], before["vdd"] - top * before["r_load"]], [0, top], color=GRAY,
                linewidth=1.2)
    ax.plot([q["vdd"], q["vdd"] - top * q["r_load"]], [0, top], color=BLUE, linewidth=2.5,
            label=f"Load line: {load_label}")
    _draw_q(ax, q, "vds", before)
    low = min(0, *(p["vds"] for p in shown))
    ax.set_xlim(low, 1.05 * max(p["vdd"] for p in shown))
    ax.set_ylim(0, top)
    return fig
