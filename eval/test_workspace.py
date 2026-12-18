"""No credentials, original claims or documents are modified."""

import unittest
from test_desk import app
from workspace import Browse
from fastapi import HTTPException


class DeskViews(unittest.TestCase):
    def setUp(self):
        self.user = dict(id="CU-10001", role="customer")

    def get(self, **kwargs):
        return app.browse("claims", Browse(user=self.user, **kwargs))

    def test_foreign_detail(self):
        self.assertEqual(self.get(claim="CL-26-0001378")["total"], 0)

    def test_owned_detail(self):
        r = self.get(claim="CL-26-0001998")["rows"][0]
        self.assertTrue(r["items"])
        self.assertIn("calculation", r)
        self.assertFalse(set(r) & {"phone", "fraud_flag", "email", "remarks"})

    def test_bound_search(self):
        self.assertEqual(self.get(query="' OR 1=1 --")["total"], 0)

    def test_filter(self):
        self.assertTrue(
            all(r["status"] == "settled" for r in self.get(category="settled")["rows"])
        )

    def test_unknown_role(self):
        self.user.update(role="claims_manager")
        for view in ("library", "claims"):
            with self.assertRaises(HTTPException):
                app.browse(view, Browse(user=self.user))

    def test_restricted_search(self):
        for q in [
            "SIU",
            "password",
            "Authorisation_CL",
            "fraud",
            "assistant",
            "CL-26-000",
        ]:
            self.assertEqual(
                app.browse("library", Browse(user=self.user, query=q))["total"], 0
            )

    def test_library(self):
        x = app.browse(
            "library", Browse(user=self.user, category="v4", query="depreciation")
        )
        self.assertTrue(x["total"])
        for row in x["rows"]:
            self.assertEqual(row["version"], "v4")
            self.assertIn("excerpt", row)

    def test_refused_preview(self):
        r = app.ask(
            app.Ask(user=self.user, question="Status CL-26-0001378?", previews=True)
        )
        self.assertTrue(r["refused"])
        self.assertNotIn("evidence", r)

    def test_manager_preview(self):
        r = app.ask(
            app.Ask(
                user=dict(id="ST-031", role="claims_manager"),
                question="SIU recommendation CL-26-0005252?",
                previews=True,
            )
        )
        self.assertFalse(r["refused"])
        self.assertNotIn("excerpt", r["evidence"][0])

    def test_no_letter_preview(self):
        r = app.ask(
            app.Ask(
                user=dict(id="ST-003", role="claims_executive"),
                question="Aadhaar for CL-26-0002846",
                previews=True,
            )
        )
        self.assertNotIn("excerpt", r["evidence"][0])


if __name__ == "__main__":
    unittest.main()
