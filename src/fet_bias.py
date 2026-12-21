"""DC Q-point of the nine Lab 06 circuits (EE01-EE09). Units: mA, kOhm, V, mA/V^2.

Every device follows ID = K*(VGS - V0)^2 and every circuit VGS = VB - ID*RB, so one solver is
enough. For a JFET or d-MOSFET the Shockley equation gives K = IDSS/VP^2 and V0 = VP.
"""
import math

from jfet_model import check_device, require
from mosfet_bias import check_mosfet
from self_bias import VOLTAGE_EPSILON

JFET, D_MOSFET, E_MOSFET = "JFET", "d-MOSFET", "e-MOSFET"
FIXED, SELF, DIVIDER, FEEDBACK = "Fixed Bias", "Self-Bias", "Voltage Divider", "Drain Feedback"

# EE01 and EE05 are our own choices (see docs/lab06.md); the rest come from the handout.
CASES = {
    "EE01": (JFET, FIXED, dict(vdd=15, vgg=-2, rd=2, idss=8, vp=-4)),
    "EE02": (JFET, SELF, dict(vdd=15, rd=2, rs=1, idss=8, vp=-4)),
    "EE03": (JFET, DIVIDER, dict(vdd=15, r1=400, r2=100, rd=1, rs=1, idss=8, vp=-4)),
    "EE04": (D_MOSFET, FIXED, dict(vdd=15, vgg=1, rd=0.5, idss=8, vp=-4)),
    "EE05": (D_MOSFET, SELF, dict(vdd=15, rd=0.5, rs=1, idss=8, vp=-4)),
    "EE06": (D_MOSFET, DIVIDER, dict(vdd=15, r1=400, r2=100, rd=0.5, rs=0.2, idss=8, vp=-4)),
    "EE07": (E_MOSFET, FIXED, dict(vdd=15, vgg=4, rd=2, k=1, vt=2)),
    "EE08": (E_MOSFET, DIVIDER, dict(vdd=15, r1=200, r2=100, rd=2, rs=0.5, k=0.5, vt=2)),
    "EE09": (E_MOSFET, FEEDBACK, dict(vdd=12, rd=2, k=1, vt=2)),
}


def solve_case(case, values):
    """Return the Q-point, node voltages, status and reasons for one EE case.

    With x = VGS - V0 the two equations give K*RB*x^2 + x - (VB - V0) = 0.
    Conduction needs x > 0, so the negative root is rejected.
    """
    device, bias, _ = CASES[case]
    vdd, rd, rs = values["vdd"], values["rd"], values.get("rs", 0.0)
    require("VDD", vdd, vdd > 0, "must be greater than 0 V")
    require("RD", rd, rd >= 0, "must be 0 kOhm or more")
    require("RS", rs, rs >= 0, "must be 0 kOhm or more")
    if device == E_MOSFET:
        k, v0 = values["k"], values["vt"]
        check_mosfet(k, v0, "VT")
    else:
        check_device(values["idss"], values["vp"])
        k, v0 = values["idss"] / values["vp"] ** 2, values["vp"]

    vb, rb = 0.0, rs
    if bias == FIXED:
        vb = values["vgg"]
        require("VGG", vb, True, "must be a number")
    elif bias == DIVIDER:
        r1, r2 = values["r1"], values["r2"]
        require("R1", r1, r1 >= 1e-6, "must be greater than 0 kOhm")
        require("R2", r2, r2 >= 1e-6, "must be greater than 0 kOhm")
        vb = vdd * r2 / (r1 + r2)
    elif bias == FEEDBACK:
        vb, rb = vdd, rd  # the gate sits at VD = VDD - ID*RD because IG is about 0

    q = {"device": device, "bias": bias, "k": k, "v0": v0, "vb": vb, "rb": rb,
         "vdd": vdd, "r_load": rd + rs, "rejected_id_ma": None, "rejected_vgs": None}
    if vb <= v0:
        id_ma, vgs, overdrive = 0.0, vb, 0.0
    else:
        root = math.sqrt(1 + 4 * k * rb * (vb - v0))
        # Same value as (-1 + root) / (2*K*RB), but it also works when RB = 0.
        overdrive = 2 * (vb - v0) / (1 + root)
        id_ma, vgs = k * overdrive ** 2, v0 + overdrive
        if k * rb > 0:
            rejected = -(1 + root) / (2 * k * rb)
            q.update(rejected_id_ma=k * rejected ** 2, rejected_vgs=v0 + rejected)

    vs, vd = id_ma * rs, vdd - id_ma * rd
    q.update(id_ma=id_ma, vgs=vgs, vds=vd - vs, vg=vgs + vs, vs=vs, vd=vd, overdrive=overdrive)
    reasons = []
    if device == JFET and vgs > VOLTAGE_EPSILON:
        reasons.append("GATE_FORWARD")
    if q["vds"] < overdrive - VOLTAGE_EPSILON:
        reasons.append("NOT_SATURATED")
    status = "WARNING" if reasons else "CUTOFF" if vb <= v0 else "OK"
    return {**q, "reasons": reasons, "status": status}


def curve_for(q, count=101):
    """Return [(VGS, ID), ...] covering the threshold, VGS = 0 V and the Q-point."""
    v0, vgs = q["v0"], q["vgs"]
    if q["device"] == JFET:
        last = max(0.0, vgs)
    else:
        last = max(2 * v0, abs(v0) / 4, vgs + q["overdrive"] / 4)
    points = [(min(0.0, v0, vgs), 0.0)]
    for i in range(count):
        x = (last - v0) * i / (count - 1)
        points.append((v0 + x, q["k"] * x ** 2))
    return points
