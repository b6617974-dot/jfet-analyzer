"""N-channel enhancement MOSFET with voltage-divider bias. Units: mA, kOhm, V, mA/V^2."""
import math

from jfet_model import require
from self_bias import VOLTAGE_EPSILON


def check_mosfet(k, vth, name="VTH"):
    require("K", k, k >= 1e-9, "must be greater than 0 mA/V^2")
    require(name, vth, vth >= 1e-6, "must be greater than 0 V for an enhancement MOSFET")


def solve_divider_bias(vdd, r1, r2, rd, rs, k, vth):
    """Return the Q-point, its status and the root that was rejected.

    With x = VGS - VTH, putting ID = K*x^2 into VGS = VG - ID*RS gives
    K*RS*x^2 + x - (VG - VTH) = 0. Conduction needs x > 0, so the negative root is rejected.
    """
    check_mosfet(k, vth)
    require("VDD", vdd, vdd > 0, "must be greater than 0 V")
    require("R1", r1, r1 >= 1e-6, "must be greater than 0 kOhm")
    require("R2", r2, r2 >= 1e-6, "must be greater than 0 kOhm")
    require("RD", rd, rd >= 0, "must be 0 kOhm or more")
    require("RS", rs, rs >= 0, "must be 0 kOhm or more")

    vg = vdd * r2 / (r1 + r2)
    q = {"vg": vg, "rejected_id_ma": None, "rejected_vgs": None}
    if vg <= vth:
        return {**q, "id_ma": 0.0, "vgs": vg, "vds": vdd, "overdrive": 0.0, "status": "CUTOFF"}

    root = math.sqrt(1 + 4 * k * rs * (vg - vth))
    # Same value as (-1 + root) / (2*K*RS), but it also works when RS = 0.
    overdrive = 2 * (vg - vth) / (1 + root)
    id_ma = k * overdrive ** 2
    vds = vdd - id_ma * (rd + rs)
    if k * rs > 0:
        rejected = -(1 + root) / (2 * k * rs)
        q.update(rejected_id_ma=k * rejected ** 2, rejected_vgs=vth + rejected)
    saturated = vds >= overdrive - VOLTAGE_EPSILON
    return {**q, "id_ma": id_ma, "vgs": vth + overdrive, "vds": vds, "overdrive": overdrive,
            "status": "OK" if saturated else "WARNING"}


def mosfet_curve_points(k, vth, vg, count=101):
    """Return [(VGS, ID), ...] from 0 V to past both the threshold and the gate voltage."""
    last = max(vg, 2 * vth)
    points = [(0.0, 0.0)]
    for i in range(count):
        vgs = vth + (last - vth) * i / (count - 1)
        points.append((vgs, k * (vgs - vth) ** 2))
    return points
