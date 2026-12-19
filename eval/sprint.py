"""Cross-filter and routing regressions, using the local room read-only."""

import unittest
from test_desk import answer, app


class Sprint(unittest.TestCase):
    def test_combined(self):
        with app.connect() as db:
            n = db.execute(
                """SELECT COUNT(*) FROM claims WHERE loss_city='Pune' AND cause='collision' AND status='settled' AND mode='cashless' AND loss_date BETWEEN '2026-06-01' AND '2026-11-30'"""
            ).fetchone()[0]
        self.assertEqual(
            answer(
                "How many settled cashless collision claims in Pune between 1 June 2026 and 30 November 2026?"
            )["value"],
            n,
        )

    def test_unknown_filter(self):
        for query in [
            "Count luxury claims in Pune",
            "How many settled claims in London?",
            "Count claims before yesterday",
            "Count approved or rejected claims",
        ]:
            self.assertIsNone(answer(query)["value"])

    def test_count_privacy(self):
        self.assertTrue(answer("Count flood claims in Pune", "CU-10001")["refused"])

    def test_policy_conflict(self):
        self.assertIsNone(
            answer("Under v5 how soon must I report on LS-PC-26-004796?")["value"]
        )

    def test_conflicting_date(self):
        self.assertIsNone(
            answer("Version 3 policy starting 20 December 2026 reporting window?")[
                "value"
            ]
        )

    def test_paid_boundary(self):
        self.assertNotIn(
            "Estimated payable",
            answer("Was CL-26-0001378 reported within the allowed time?")["answer"],
        )

    def test_version_context(self):
        self.assertEqual(
            answer("How long to report a loss under version 3?")["value"], "7 days"
        )

    def test_mode(self):
        with app.connect() as db:
            n = db.execute(
                "SELECT COUNT(*) FROM claims WHERE mode='reimbursement' AND intimation_date >= '2026-12-01'"
            ).fetchone()[0]
        self.assertEqual(
            answer("Count reimbursement claims reported since 1 December 2026")[
                "value"
            ],
            n,
        )


if __name__ == "__main__":
    unittest.main()
