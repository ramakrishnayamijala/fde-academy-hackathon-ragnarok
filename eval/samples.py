"""Generate five fictional fixtures outside DATA_DIR."""

from pathlib import Path
import pymupdf as pdf

root = Path(__file__).resolve().parents[1] / "demo_documents"
root.mkdir(exist_ok=True)
base = "Claim number: CL-26-0001847\nPolicy number: LS-PC-26-015257\nGarage ID: G-166\n"


def fixture(name, pages):
    doc = pdf.open()
    for title, body in pages:
        p = doc.new_page()
        p.draw_rect((0, 0, 595, 115), fill=(0.19, 0.12, 0.22))
        p.insert_text(
            (44, 50),
            "LANESURE    /    FICTIONAL DEMO    /    SYNTHETIC DATA",
            fontsize=11,
            color=(1, 0.88, 0.65),
        )
        p.insert_text((44, 90), title, fontsize=23, color=(1, 1, 1))
        p.insert_text((44, 167), body, fontsize=13, lineheight=1.8)
        p.insert_text(
            (44, 780),
            "Training sample only    /    No legal or financial validity",
            fontsize=10,
        )
    doc.save(root / ("Sample_" + name + ".pdf"))


fixture(
    "Motor_Claim_Form",
    [
        (
            "Motor claim form",
            base
            + "Accident date: 2026-12-13\nIntimation date: 2026-12-14\nCollision in Delhi. No third party injury.\nClaimed amount: INR 25600",
        ),
        ("Driving licence", base + "Synthetic driver credential for training only."),
        (
            "Registration certificate",
            base + "Synthetic vehicle credential for training only.",
        ),
        (
            "Repair invoice",
            base + "Parts: INR 22400\nLabour: INR 3200\nInvoice total: INR 25600",
        ),
    ],
)
fixture(
    "Garage_Repair_Estimate",
    [
        (
            "Garage repair estimate".replace("Garage repair", "Repair"),
            base
            + "Parts cost: INR 22400\nLabour cost: INR 3200\nRepair estimate: INR 25600",
        )
    ],
)
fixture(
    "Surveyor_Report",
    [
        (
            "Surveyor report",
            base
            + "Observations: Collision repair in Delhi. No third party injury.\nAssessed amount: INR 25600\nAssessment before deductions.",
        )
    ],
)
fixture(
    "Incomplete_Motor_Claim",
    [
        (
            "Motor claim form",
            "Claim number: CL-26-0001847\nAccident date: 2026-12-13\nCollision in Delhi.",
        )
    ],
)
fixture(
    "Conflicting_Garage_Invoice",
    [
        (
            "Garage invoice",
            base + "Parts: INR 22400\nLabour: INR 6200\nInvoice total: INR 28600",
        )
    ],
)
