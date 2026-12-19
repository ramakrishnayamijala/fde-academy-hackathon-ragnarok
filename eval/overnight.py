from test_desk import answer, app
import unittest
from workspace import Browse


class Regression(unittest.TestCase):
    def test_filters(self):
        self.assertEqual(answer("How many flood claims are referred?")["value"], 0)
        self.assertEqual(
            answer("How many claims are waiting for a survey?")["value"], 53
        )

    def test_wording(self):
        self.assertEqual(
            answer("Under wording version 3 how soon to report?")["value"], "7 days"
        )
        self.assertEqual(
            answer("What is the consumables cap under wording version 6?")["value"],
            "not_found",
        )

    def test_month(self):
        self.assertEqual(
            answer("Fibreglass depreciation from January 2027?")["value"], "25%"
        )

    def test_admissible(self):
        self.assertEqual(answer("Admissible amount CL-26-0004167?")["value"], 30900)

    def test_multilingual(self):
        self.assertEqual(
            answer("CL-26-0001378 kahan tak pahuncha?")["value"], "settled"
        )

    def test_derived(self):
        self.assertEqual(
            answer("Date of the complaint on the call CL-26-0003158?")["value"],
            "9 December 2026",
        )

    def test_explanation(self):
        answer("How much is payable on CL-26-0004167?", session="x")
        self.assertEqual(
            answer("How did you calculate that?", session="x")["value"], 30900
        )

    def test_simulation(self):
        req = Browse(
            user=dict(id="ST-003", role="claims_executive"),
            claim="CL-26-0004167",
            deductible=0,
        )
        result = app.browse("simulate", req)
        self.assertEqual(result, dict(original=30900, hypothetical=33400))
        req.user = app.User(id="CU-11638", role="customer")
        with self.assertRaises(app.HTTPException):
            app.browse("simulate", req)


if __name__ == "__main__":
    unittest.main()
