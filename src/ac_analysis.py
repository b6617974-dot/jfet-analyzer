"""Small-signal common-source gain. Units: mS, kOhm (mS x kOhm has no unit)."""


def common_source_gain(q, idss_ma, vp, rd, rs):
    """Return gm and voltage gain at Q-point q, or None when the DC model does not apply.

    Ignores ro and any external load.
    """
    if q["status"] != "OK":
        return None
    gm = 2 * idss_ma / abs(vp) * (1 - q["vgs"] / vp)
    return {
        "gm_ms": gm,
        "av_bypassed": -gm * rd,
        "av_unbypassed": -gm * rd / (1 + gm * rs),
    }
