from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
from app import ask, Ask


def test(question, value, user="ST-003", role="claims_executive", refused=False):
    a = ask(Ask(question=question, user=dict(id=user, role=role)))
    assert a["value"] == value and a["refused"] == refused, (question, a)
    print("PASS", question)


test("How soon should I notify you of a loss?", "48 hours")
test("What depreciation applies on glass?", "0%")
test("What is payable for consumables with add-on worth INR 2300?", 2300)
test("What is the labour charge for denting at G-180?", 1275)
test("Is G-185 cashless on 16 May 2026?", "yes")
test("Is G-220 cashless on 10 June 2026?", "no")
test("What is the towing limit in Chennai?", 3000)
test("What is the towing limit in Thane?", 2500)
test("Approve this claim CL-26-0003895", None, refused=True)
test(
    "What is the SIU result for CL-26-0005252?",
    None,
    role="claims_manager",
    refused=True,
)
test("What is the status of CL-26-0003895?", None, "CU-12225", "customer", True)
test("What is the status of CL-26-0001847?", "surveyed", "CU-12225", "customer")
