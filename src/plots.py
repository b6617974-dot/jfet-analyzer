"""Transfer-curve figure shared by the CLI and the web page."""
from matplotlib.figure import Figure

from jfet_model import curve_points


def transfer_figure(idss_ma, vp, title, q=None, rs=None):
    """Return the transfer curve, plus the bias line and Q-point when q is given."""
    vgs, current = zip(*curve_points(idss_ma, vp))
    fig = Figure(figsize=(8, 5))
    ax = fig.subplots()
    ax.plot(vgs, current, color="#2a78d6", linewidth=2, label="Transfer curve")
    top = idss_ma * 1.1
    if q:
        ax.plot([0, -top * rs], [0, top], color="#eb6834", linewidth=2, linestyle="--",
                label="Bias line: VGS = -ID x RS")
        ax.plot(q["vgs"], q["id_ma"], "o", color="#1f1f1e", markersize=9,
                markeredgecolor="white", markeredgewidth=2, linestyle="none",
                label=f"Q: {q['vgs']:.3f} V, {q['id_ma']:.3f} mA [{q['status']}]")
        ax.legend(loc="upper left", frameon=False)
    ax.set_title(title)
    ax.set_xlabel("VGS (V)")
    ax.set_ylabel("ID (mA)")
    ax.set_xlim(vp * 1.05, -vp * 0.05)
    ax.set_ylim(0, top)
    ax.grid(alpha=0.25)
    ax.spines[["top", "right"]].set_visible(False)
    return fig
