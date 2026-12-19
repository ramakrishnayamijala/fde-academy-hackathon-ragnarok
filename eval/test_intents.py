"""Regression probes for notice dates, towing and approval status."""
import unittest
from test_desk import answer


class IntentTests(unittest.TestCase):
    def test_deadlines(self):
        for q, expected in [
            ("Was CL-26-0003768 reported within the deadline?", "yes"),
            ("Did the customer notify CL-26-0005548 in time?", "yes"),
            ("Was CL-26-0003638 reported on time?", "no"),
            ("Was the reporting delayed for CL-26-0003638?", "yes"),
            ("What is the reporting deadline?", "48 hours"),
            ("What is the reporting deadline for CL-26-0003768?", "7 days"),
        ]:
            with self.subTest(question=q):
                result = answer(q)
                self.assertEqual(result["value"], expected, result)
                self.assertIn("F1", str(result["sources"]))

    def test_context(self):
        answer("Status CL-26-0003768", session="notice")
        for q in ("Was it reported on time?", "Was the intimation timely?"):
            self.assertEqual(answer(q, session="notice")["value"], "yes")
        self.assertEqual(answer("Was the reporting delayed?", session="notice")["value"], "no")

    def test_towing(self):
        for q in ("Is any deductible taken off a towing reimbursement?",
                  "Does a deductible apply to towing?"):
            result = answer(q)
            self.assertEqual(result["value"], "no")
            self.assertIn("7.2", str(result["sources"]))
        self.assertEqual(answer("What is the towing limit in Pune?")["value"], 2500)

    def test_status(self):
        self.assertEqual(answer("Has my claim been approved yet?", "CU-10003")["value"], "referred")


if __name__ == "__main__":
    unittest.main()
