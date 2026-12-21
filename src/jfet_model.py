"""N-channel JFET transfer model. Units: mA, V."""
import math


def require(name, value, ok, rule):
    """Raise ValueError naming the field when value is not finite or breaks its rule."""
    if not math.isfinite(value) or not ok:
        raise ValueError(f"{name} {rule} (got {value:g})")
    # Far beyond any real part, and small enough that the formulas cannot overflow.
    if abs(value) > 1e9:
        raise ValueError(f"{name} is too large (got {value:g})")


def check_device(idss_ma, vp):
    require("IDSS", idss_ma, idss_ma >= 1e-9, "must be greater than 0 mA")
    require("VP", vp, vp <= -1e-6, "must be less than 0 V for an N-channel device")


def drain_current(idss_ma, vp, vgs):
    """Return {"id_ma", "status"} from the Shockley equation."""
    check_device(idss_ma, vp)
    require("VGS", vgs, vgs <= 0, "must be 0 V or less")
    # Below VP the squared term grows again, so cutoff must be handled first.
    if vgs <= vp:
        return {"id_ma": 0.0, "status": "CUTOFF"}
    return {"id_ma": idss_ma * (1 - vgs / vp) ** 2, "status": "OK"}


def curve_points(idss_ma, vp, count=101):
    """Return [(VGS, ID), ...] with evenly spaced VGS from VP to 0 V."""
    check_device(idss_ma, vp)
    points = []
    for i in range(count):
        vgs = vp - vp * i / (count - 1)
        points.append((vgs, drain_current(idss_ma, vp, vgs)["id_ma"]))
    return points
