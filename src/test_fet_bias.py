"""Lab 06 checks for EE01-EE09. Hand calculations are in docs/lab06.md."""
import math
import unittest

from fet_bias import CASES, curve_for, solve_case
from mosfet_bias import solve_divider_bias
from self_bias import solve_self_bias


def solve(case, **changes):
    return solve_case(case, {**CASES[case][2], **changes})


class FetBiasTests(unittest.TestCase):
    def test_reference_q_points(self):
        root15, ee06 = math.sqrt(15), (2.4 - math.sqrt(3.8)) / 0.04
        expected = {  # ID, VGS, VDS from hand calculation
            "EE01": (2, -2, 11),
            "EE02": (2, -2, 9),
            "EE03": (8 - root15, root15 - 5, 2 * root15 - 1),
            "EE04": (12.5, 1, 8.75),
            "EE05": (2, -2, 12),
            "EE06": (ee06, 3 - 0.2 * ee06, 15 - 0.7 * ee06),
            "EE07": (4, 4, 7),
            "EE08": (2, 4, 10),
            "EE09": (4, 4, 4),
        }
        self.assertEqual(set(expected), set(CASES))
        for case, values in expected.items():
            q = solve(case)
            with self.subTest(case=case):
                for key, value in zip(("id_ma", "vgs", "vds"), values):
                    self.assertAlmostEqual(q[key], value)
                self.assertEqual(q["status"], "OK")

    def test_nodes_and_equations_agree(self):
        for case in CASES:
            for vdd in (3, 9, 15, 40):
                for rd in (0, 0.3, 5):
                    q = solve(case, vdd=vdd, rd=rd)
                    with self.subTest(case=case, vdd=vdd, rd=rd):
                        self.assertAlmostEqual(q["vg"] - q["vs"], q["vgs"])
                        self.assertAlmostEqual(q["vd"] - q["vs"], q["vds"])
                        self.assertAlmostEqual(q["vgs"], q["vb"] - q["id_ma"] * q["rb"])
                        self.assertAlmostEqual(q["vds"], vdd - q["id_ma"] * q["r_load"])
                        self.assertAlmostEqual(
                            q["id_ma"], q["k"] * max(0, q["vgs"] - q["v0"]) ** 2)

    def test_same_as_the_separate_lab05_solvers(self):
        for vdd in (6, 8, 15):
            for rs in (0, 0.5, 3):
                lab5 = solve_self_bias(vdd, 2, rs, 8, -4)
                q = solve("EE02", vdd=vdd, rs=rs)
                mosfet5 = solve_divider_bias(vdd, 200, 100, 2, rs, 0.5, 2)
                mosfet = solve("EE08", vdd=vdd, rs=rs)
                with self.subTest(vdd=vdd, rs=rs):
                    for new, old in ((q, lab5), (mosfet, mosfet5)):
                        self.assertEqual(new["status"], old["status"])
                        for key in ("id_ma", "vgs", "vds"):
                            self.assertAlmostEqual(new[key], old[key])

    def test_cutoff(self):
        for case, change in (("EE07", {"vgg": 1.5}), ("EE07", {"vgg": 2}), ("EE01", {"vgg": -5}),
                             ("EE08", {"vt": 6}), ("EE09", {"vdd": 2})):
            q = solve(case, **change)
            with self.subTest(case=case, change=change):
                self.assertEqual((q["status"], q["id_ma"]), ("CUTOFF", 0))
                self.assertAlmostEqual(q["vds"], q["vdd"])

    def test_low_supply_is_not_a_valid_q_point(self):
        q = solve("EE02", vdd=6)
        self.assertEqual((q["status"], q["reasons"]), ("WARNING", ["NOT_SATURATED"]))
        self.assertEqual(solve("EE02", vdd=8)["status"], "OK")

    def test_positive_vgs_is_allowed_only_for_mosfets(self):
        q = solve("EE01", vgg=0.5, rd=0.5)
        self.assertEqual((q["status"], q["reasons"]), ("WARNING", ["GATE_FORWARD"]))
        self.assertEqual(solve("EE03", r1=50, rd=0)["reasons"], ["GATE_FORWARD"])
        self.assertEqual(solve("EE04")["status"], "OK")

    def test_invalid_input_names_the_field(self):
        for case, (_, _, values) in CASES.items():
            for key in values:
                bad = 1 if key == "vp" else math.nan if key == "vgg" else -1
                with self.subTest(case=case, key=key), \
                        self.assertRaisesRegex(ValueError, f"^{key.upper()} "):
                    solve(case, **{key: bad})

    def test_curve_covers_the_q_point(self):
        for case, change in [(c, {}) for c in CASES] + [("EE01", {"vgg": -6}), ("EE07", {"vgg": -1})]:
            q = solve(case, **change)
            vgs = [v for v, _ in curve_for(q)]
            with self.subTest(case=case, change=change):
                self.assertTrue(min(vgs) <= q["vgs"] <= max(vgs))
                self.assertEqual(vgs, sorted(vgs))


if __name__ == "__main__":
    unittest.main()
