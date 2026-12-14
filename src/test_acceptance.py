"""Acceptance checks. Expected values come from docs/hand-calculation.md."""
import math
import unittest

from ac_analysis import common_source_gain
from jfet_model import curve_points, drain_current
from mosfet_bias import solve_divider_bias
from self_bias import compare, solve_self_bias


class TransferTests(unittest.TestCase):
    def check(self, vgs, expected_ma, status, idss=8):
        result = drain_current(idss, -4, vgs)
        self.assertAlmostEqual(result["id_ma"], expected_ma)
        self.assertEqual(result["status"], status)

    def test_ac01_zero_vgs_gives_idss(self):
        self.check(0, 8, "OK")

    def test_ac02_cutoff(self):
        self.check(-4, 0, "CUTOFF")
        self.check(-5, 0, "CUTOFF")  # the square law alone would give 0.5 mA here

    def test_ac03_midpoint(self):
        self.check(-2, 2, "OK")

    def test_ac06_invalid_input_names_the_field(self):
        cases = [
            ("VP", (8, 0, -2)),
            ("VP", (8, 4, -2)),
            ("VGS", (8, -4, 1)),
            ("IDSS", (0, -4, -2)),
            ("IDSS", (math.nan, -4, -2)),
            ("VP", (8, -math.inf, -2)),
            ("VGS", (8, -4, math.nan)),
        ]
        for field, args in cases:
            with self.subTest(args=args), self.assertRaisesRegex(ValueError, f"^{field} "):
                drain_current(*args)

    def test_ac09_current_follows_idss(self):
        self.check(-2, 2.5, "OK", idss=10)

    def test_curve_matches_reference_table(self):
        self.assertEqual(
            curve_points(8, -4, 5), [(-4, 0), (-3, 0.5), (-2, 2), (-1, 4.5), (0, 8)]
        )


class SelfBiasTests(unittest.TestCase):
    J4 = dict(vdd=15, rd=2, rs=1, idss_ma=8, vp=-4)

    def solve(self, **changes):
        return solve_self_bias(**{**self.J4, **changes})

    def check(self, q, id_ma, vgs, vds, status):
        self.assertAlmostEqual(q["id_ma"], id_ma)
        self.assertAlmostEqual(q["vgs"], vgs)
        self.assertAlmostEqual(q["vds"], vds)
        self.assertEqual(q["status"], status)

    def test_ac04_normal_bias(self):
        q = self.solve()
        self.check(q, 2, -2, 9, "OK")
        self.assertAlmostEqual(q["rejected_id_ma"], 8)

    def test_ac05_low_supply_warns(self):
        q = self.solve(vdd=6)
        self.check(q, 2, -2, 0, "WARNING")
        self.assertAlmostEqual(q["min_vdd"], 8)

    def test_supply_exactly_at_the_limit_is_ok(self):
        self.check(self.solve(vdd=8), 2, -2, 2, "OK")
        self.assertEqual(self.solve(vdd=7.99)["status"], "WARNING")

    def test_ac06_invalid_input_names_the_field(self):
        cases = [("VP", "vp", 4), ("VDD", "vdd", 0), ("RD", "rd", -1),
                 ("RS", "rs", -1), ("IDSS", "idss_ma", 0), ("RS", "rs", math.nan)]
        for field, key, value in cases:
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, f"^{field} "):
                self.solve(**{key: value})

    def test_ac07_compare_with_my_answer(self):
        q = self.solve()
        self.assertTrue(compare("ID", 2.01, q)["match"])
        self.assertFalse(compare("ID", 2.1, q)["match"])
        wrong_root = compare("ID", 8, q)
        self.assertFalse(wrong_root["match"])
        self.assertTrue(wrong_root["is_rejected_root"])
        self.assertTrue(compare("VGS", -8, q)["is_rejected_root"])
        self.assertTrue(compare("VDS", 0.005, self.solve(vdd=6))["match"])

    def test_ac08_zero_rs(self):
        q = self.solve(rs=0)
        self.check(q, 8, 0, -1, "WARNING")
        self.assertIsNone(q["rejected_id_ma"])

    def test_agrees_with_bisection(self):
        for idss in (0.1, 8, 50):
            for vp in (-0.5, -4, -10):
                for rs in (0.001, 0.3, 1, 100):
                    low, high = vp, 0.0
                    for _ in range(100):
                        mid = (low + high) / 2
                        if mid + drain_current(idss, vp, mid)["id_ma"] * rs > 0:
                            high = mid
                        else:
                            low = mid
                    q = self.solve(idss_ma=idss, vp=vp, rs=rs)
                    with self.subTest(idss=idss, vp=vp, rs=rs):
                        self.assertAlmostEqual(q["vgs"], low, places=9)
                        self.assertTrue(vp <= q["vgs"] <= 0)


class AcTests(unittest.TestCase):
    def gain(self, vdd=15, rd=2, rs=1, idss=8, vp=-4):
        q = solve_self_bias(vdd, rd, rs, idss, vp)
        return common_source_gain(q, idss, vp, rd, rs)

    def test_a1_gain(self):
        ac = self.gain()
        self.assertAlmostEqual(ac["gm_ms"], 2)
        self.assertAlmostEqual(ac["av_bypassed"], -4)
        self.assertAlmostEqual(ac["av_unbypassed"], -4 / 3)

    def test_gm_is_the_slope_of_the_transfer_curve(self):
        step = 1e-5
        slope = (drain_current(8, -4, -2 + step)["id_ma"]
                 - drain_current(8, -4, -2 - step)["id_ma"]) / (2 * step)
        self.assertAlmostEqual(self.gain()["gm_ms"], slope, places=6)

    def test_no_gain_when_dc_model_fails(self):
        self.assertIsNone(self.gain(vdd=6))


class MosfetTests(unittest.TestCase):
    M1 = dict(vdd=12, r1=1000, r2=1000, rd=2, rs=1, k=0.5, vth=2)

    def solve(self, **changes):
        return solve_divider_bias(**{**self.M1, **changes})

    def test_m1_normal_bias(self):
        q = self.solve()
        for key, expected in (("vg", 6), ("id_ma", 2), ("vgs", 4), ("vds", 6),
                              ("rejected_id_ma", 8), ("rejected_vgs", -2)):
            self.assertAlmostEqual(q[key], expected)
        self.assertEqual(q["status"], "OK")

    def test_large_rd_warns(self):
        q = self.solve(rd=5)
        self.assertAlmostEqual(q["vds"], 0)
        self.assertEqual(q["status"], "WARNING")

    def test_gate_below_threshold_is_cutoff(self):
        q = self.solve(vth=6)
        self.assertEqual((q["id_ma"], q["vgs"], q["vds"], q["status"]), (0, 6, 12, "CUTOFF"))

    def test_zero_rs(self):
        q = self.solve(rs=0, rd=0.5)
        self.assertAlmostEqual(q["id_ma"], 8)
        self.assertAlmostEqual(q["vds"], 8)
        self.assertIsNone(q["rejected_id_ma"])

    def test_solution_satisfies_both_equations(self):
        for k in (0.01, 0.5, 20):
            for rs in (0.01, 1, 50):
                q = self.solve(k=k, rs=rs)
                with self.subTest(k=k, rs=rs):
                    self.assertAlmostEqual(q["id_ma"], k * (q["vgs"] - 2) ** 2)
                    self.assertAlmostEqual(q["vgs"], 6 - q["id_ma"] * rs)
                    self.assertGreater(q["vgs"], 2)

    def test_invalid_input_names_the_field(self):
        for field in ("VDD", "R1", "R2", "RD", "RS", "K", "VTH"):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, f"^{field} "):
                self.solve(**{field.lower(): -1})


if __name__ == "__main__":
    unittest.main()
