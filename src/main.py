"""Command-line entry point for the JFET analyzer."""
import argparse
import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from jfet_model import curve_points, drain_current
from self_bias import compare, solve_self_bias

OUTPUTS = Path(__file__).resolve().parent.parent / "outputs"


def save_plot(filename, idss_ma, vp, title, q=None, rs=None):
    """Plot the transfer curve, plus the bias line and Q-point when q is given."""
    vgs, current = zip(*curve_points(idss_ma, vp))
    fig, ax = plt.subplots(figsize=(8, 5))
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
    OUTPUTS.mkdir(exist_ok=True)
    path = OUTPUTS / filename
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"\nPlot saved: {path}")


def run_transfer(args):
    # Compute first so invalid input stops the run before anything is printed or saved.
    single = None if args.vgs is None else drain_current(args.idss, args.vp, args.vgs)
    table = curve_points(args.idss, args.vp, 5)
    print("VGS (V)    ID (mA)")
    for vgs, current in table:
        print(f"{vgs:7.3f}  {current:9.4f}")
    if single:
        print(f"\nAt VGS = {args.vgs:g} V: ID = {single['id_ma']:.4f} mA  [{single['status']}]")
    save_plot("transfer_curve.png", args.idss, args.vp,
              f"N-channel JFET transfer curve (IDSS = {args.idss:g} mA, VP = {args.vp:g} V)")


def run_bias(args):
    q = solve_self_bias(args.vdd, args.rd, args.rs, args.idss, args.vp)
    mine = [("ID", args.my_id, "mA"), ("VGS", args.my_vgs, "V"), ("VDS", args.my_vds, "V")]
    checks = [(name, value, unit, compare(name, value, q))
              for name, value, unit in mine if value is not None]

    print(f"Status: {q['status']}")
    print(f"IDQ  = {q['id_ma']:.4f} mA")
    print(f"VGSQ = {q['vgs']:.4f} V")
    print(f"VDSQ = {q['vds']:.4f} V")
    if q["status"] == "WARNING":
        # Round up so the printed supply is never just below the real limit.
        needed = math.ceil(q["min_vdd"] * 1000 - 1e-6) / 1000
        print("\nWARNING: model not applicable. Do not use these values as a Q-point.")
        print(f"  VDS = {q['vds']:.4f} V is below VGS - VP = {q['saturation_vds']:.4f} V.")
        print(f"  With these parts VDD must be at least {needed:g} V.")
    if q["rejected_id_ma"] is not None:
        print(f"\nRejected root: ID = {q['rejected_id_ma']:.4f} mA gives "
              f"VGS = {q['rejected_vgs']:.4f} V, below VP = {args.vp:g} V (cutoff).")
    if checks:
        print("\nMy answers (tolerance 1%):")
    for name, value, unit, result in checks:
        verdict = "MATCH" if result["match"] else "NO MATCH"
        print(f"  {name} = {value:g} {unit}: {verdict}, difference {result['difference']:+.4f} {unit}")
        if result["is_rejected_root"]:
            print("    This is the rejected root. Use the root with VP <= VGS <= 0.")
    save_plot("self_bias.png", args.idss, args.vp, "N-channel JFET self-bias", q, args.rs)


def main():
    parser = argparse.ArgumentParser(description="N-channel JFET analyzer (mA, kOhm, V)")
    commands = parser.add_subparsers(dest="command", required=True)

    transfer = commands.add_parser("transfer", help="plot ID against VGS")
    transfer.add_argument("--vgs", type=float, help="V, 0 or less: also compute ID here")
    transfer.set_defaults(run=run_transfer)

    bias = commands.add_parser("bias", help="find the self-bias Q-point")
    bias.add_argument("--vdd", type=float, required=True, help="V, greater than 0")
    bias.add_argument("--rd", type=float, required=True, help="kOhm, 0 or more")
    bias.add_argument("--rs", type=float, required=True, help="kOhm, 0 or more")
    bias.add_argument("--my-id", type=float, help="mA, your own answer to check")
    bias.add_argument("--my-vgs", type=float, help="V, your own answer to check")
    bias.add_argument("--my-vds", type=float, help="V, your own answer to check")
    bias.set_defaults(run=run_bias)

    for command in (transfer, bias):
        command.add_argument("--idss", type=float, required=True, help="mA, greater than 0")
        command.add_argument("--vp", type=float, required=True, help="V, less than 0")

    args = parser.parse_args()
    try:
        args.run(args)
    except ValueError as error:
        sys.exit(f"ERROR: {error}")


if __name__ == "__main__":
    main()
