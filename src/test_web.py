"""Web UI checks. The page must show the same results as the CLI models."""
import unittest

try:
    import flask  # noqa: F401
except ImportError:
    raise unittest.SkipTest("Flask is not installed; the CLI works without it")

from web import app

J4 = {"vdd": 15, "rd": 2, "rs": 1, "idss": 8, "vp": -4}


class WebTests(unittest.TestCase):
    def get(self, path="/jfet", **query):
        response = app.test_client().get(path, query_string=query)
        return response.status_code, response.get_data(as_text=True)

    def test_j4_normal(self):
        code, page = self.get(**J4)
        self.assertEqual(code, 200)
        for text in ('data-status="OK"', "2.0000 mA", "-2.0000 V", "9.0000 V", "data:image/png"):
            self.assertIn(text, page)

    def test_a1_gain_only_when_dc_is_ok(self):
        _, page = self.get(**J4)
        for text in ("2.0000 mS<", "-4.0000", "-1.3333"):
            self.assertIn(text, page)
        _, page = self.get(**{**J4, "vdd": 6})
        self.assertNotIn(" mS<", page)

    def test_j5_shows_numbers_with_warning(self):
        code, page = self.get(**{**J4, "vdd": 6})
        self.assertEqual(code, 200)
        for text in ('data-status="WARNING"', "0.0000 V", "8 V"):
            self.assertIn(text, page)

    def test_j6_error_shows_no_result(self):
        for change in ({"vp": 4}, {"rd": ""}, {"rs": "abc"}, {"idss": "nan"}, {"vdd": "1e308"}):
            with self.subTest(change=change):
                code, page = self.get(**{**J4, **change})
                self.assertEqual(code, 400)
                self.assertIn('role="alert"', page)
                self.assertIn(next(iter(change)).upper(), page)
                self.assertNotIn("data-status", page)

    def test_m1_mosfet_page(self):
        m1 = dict(vdd=12, r1=1000, r2=1000, rd=2, rs=1, k=0.5, vth=2)
        code, page = self.get("/mosfet", **m1)
        self.assertEqual(code, 200)
        for text in ('data-status="OK"', "2.0000 mA", "4.0000 V", "6.0000 V"):
            self.assertIn(text, page)
        _, page = self.get("/mosfet", **{**m1, "vth": 6})
        self.assertIn('data-status="CUTOFF"', page)
        code, page = self.get("/mosfet", **{**m1, "vth": -1})
        self.assertEqual(code, 400)
        self.assertIn("VTH must", page)

    def test_first_visit_shows_the_handout_examples(self):
        for path in ("/", "/jfet", "/mosfet"):
            code, page = self.get(path)
            self.assertEqual(code, 200)
            self.assertIn('data-status="OK"', page)

    def test_my_answer(self):
        _, page = self.get(**J4, my_id=8, my_vds=9)
        self.assertIn('data-check="ID" data-match="no"', page)
        self.assertIn('data-check="VDS" data-match="yes"', page)

    def test_input_is_escaped(self):
        _, page = self.get(**{**J4, "rs": '"><script>x</script>'})
        self.assertNotIn("<script>x", page)

    def test_every_ee_case_opens_with_its_reference_values(self):
        for case, current in {"EE01": "2.0000", "EE02": "2.0000", "EE03": "4.1270",
                              "EE04": "12.5000", "EE05": "2.0000", "EE06": "11.2660",
                              "EE07": "4.0000", "EE08": "2.0000", "EE09": "4.0000"}.items():
            code, page = self.get("/", case=case)
            with self.subTest(case=case):
                self.assertEqual(code, 200)
                self.assertIn('data-status="OK"', page)
                self.assertIn(f"{current} mA", page)
                self.assertEqual(page.count("data:image/png"), 2)
        self.assertEqual(self.get("/", case="EE10")[0], 404)

    def test_changed_value_is_compared_with_the_last_calculation(self):
        was = {f"was_{key}": value for key, value in J4.items()}
        _, page = self.get("/", case="EE02", **{**J4, "rs": 2}, **was)
        self.assertIn('data-compare="ID"', page)
        self.assertIn("RS จาก 1 เป็น 2 kΩ", page)
        _, page = self.get("/", case="EE02", **J4, **was)
        self.assertNotIn("data-compare", page)

    def test_invalid_case_input_shows_no_result_but_keeps_the_last_one(self):
        code, page = self.get("/", case="EE02", **{**J4, "vp": 4}, was_vp=-4)
        self.assertEqual(code, 400)
        self.assertIn("VP must", page)
        self.assertNotIn("data-status", page)
        self.assertIn('name="was_vp" value="-4"', page)

    def test_cutoff_and_warning_are_explained(self):
        _, page = self.get("/", case="EE07", vdd=15, vgg=1.5, rd=2, k=1, vt=2)
        self.assertIn('data-status="CUTOFF"', page)
        _, page = self.get("/", case="EE02", **{**J4, "vdd": 6})
        self.assertIn('data-status="WARNING"', page)


if __name__ == "__main__":
    unittest.main()
