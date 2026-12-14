"""Command-line entry point for the JFET analyzer."""
import argparse
import sys
from pathlib import Path

from jfet_model import curve_points, drain_current
from plots import transfer_figure
from self_bias import compare, round_up, solve_self_bias

OUTPUTS = Path(__file__).resolve().parent.parent / "outputs"


def save_plot(filename, figure):
    OUTPUTS.mkdir(exist_ok=True)
    path = OUTPUTS / filename
    figure.savefig(path, dpi=150, bbox_inches="tight")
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
    title = f"N-channel JFET transfer curve (IDSS = {args.idss:g} mA, VP = {args.vp:g} V)"
    save_plot("transfer_curve.png", transfer_figure(args.idss, args.vp, title))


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
        print("\nWARNING: model not applicable. Do not use these values as a Q-point.")
        print(f"  VDS = {q['vds']:.4f} V is below VGS - VP = {q['saturation_vds']:.4f} V.")
        print(f"  With these parts VDD must be at least {round_up(q['min_vdd']):g} V.")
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
    save_plot("self_bias.png", transfer_figure(args.idss, args.vp, "N-channel JFET self-bias", q, args.rs))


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
