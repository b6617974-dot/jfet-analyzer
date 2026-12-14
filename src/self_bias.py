"""N-channel JFET self-bias Q-point. Units: mA, kOhm, V (mA x kOhm = V)."""
import math

from jfet_model import check_device, require

# Keeps a supply exactly at the limit from failing on floating-point rounding.
VOLTAGE_EPSILON = 1e-9


def solve_self_bias(vdd, rd, rs, idss_ma, vp):
    """Return the Q-point, its status and the root that was rejected.

    Putting VGS = -ID*RS into ID = IDSS*(1 - VGS/VP)^2 gives a*ID^2 + b*ID + IDSS = 0.
    The larger root always has VGS below VP (cutoff), so the smaller root is the Q-point.
    """
    check_device(idss_ma, vp)
    require("VDD", vdd, vdd > 0, "must be greater than 0 V")
    require("RD", rd, rd >= 0, "must be 0 kOhm or more")
    require("RS", rs, rs >= 0, "must be 0 kOhm or more")

    a = idss_ma * (rs / vp) ** 2
    b = 2 * idss_ma * rs / vp - 1
    root = math.sqrt(1 - 4 * idss_ma * rs / vp)  # b^2 - 4*a*IDSS, simplified
    # Same value as (-b - root) / (2a), but it also works when RS = 0.
    id_ma = 2 * idss_ma / (-b + root)
    rejected = (-b + root) / (2 * a) if a > 0 else None

    vgs = 0.0 - id_ma * rs
    vds = vdd - id_ma * (rd + rs)
    saturation_vds = vgs - vp
    saturated = vds >= saturation_vds - VOLTAGE_EPSILON
    return {
        "id_ma": id_ma,
        "vgs": vgs,
        "vds": vds,
        "saturation_vds": saturation_vds,
        "min_vdd": id_ma * (rd + rs) + saturation_vds,
        "rejected_id_ma": rejected,
        "rejected_vgs": None if rejected is None else -rejected * rs,
        "status": "OK" if saturated else "WARNING",
    }


def round_up(volts):
    """Round up to 1 mV so a suggested supply is never just below the real limit."""
    return math.ceil(volts * 1000 - 1e-6) / 1000


def matches(mine, reference, is_voltage):
    # 1% allows for calculator rounding; 1% of a voltage near 0 V would allow nothing.
    tolerance = 0.01 if is_voltage and abs(reference) < 0.01 else 0.01 * abs(reference)
    return abs(mine - reference) <= tolerance


def compare(name, mine, q):
    """Compare a hand-calculated "ID", "VGS" or "VDS" with Q-point q."""
    require(f"My {name}", mine, True, "must be a number")
    key = {"ID": "id_ma", "VGS": "vgs", "VDS": "vds"}[name]
    is_voltage = name != "ID"
    match = matches(mine, q[key], is_voltage)
    rejected = q.get(f"rejected_{key}")
    return {
        "match": match,
        "difference": mine - q[key],
        "is_rejected_root": (
            not match and rejected is not None and matches(mine, rejected, is_voltage)
        ),
    }
