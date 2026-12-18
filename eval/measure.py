"""Offline retrieval diagnostics. No answer key is imported by the application."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
from evidence import search

cases = [
    ("Text PDF", "I lost my RC book", "16_", "3.4"),
    ("Text PDF", "What is the vehicle age definition?", "15_", "B5"),
    ("Text PDF", "How soon must I report a loss?", "15_", "F1"),
    (
        "Text PDF",
        "Is water entering the engine covered by Engine Protect?",
        "03_",
        "P1",
    ),
    ("Text PDF", "Does a flatbed have a reimbursement limit?", "16_", "7.3"),
    ("Text PDF", "Is the next NCB nil after a paid claim?", "15_", "G2"),
    (
        "Scan",
        "What is the flood approval ceiling for a Kolhapur executive?",
        "Circular_LS-CL-2026-44",
        "paragraphs",
    ),
    (
        "Scan",
        "Satara rainfall intimation waiver in November",
        "Circular_LS-CL-2026-41",
        "paragraphs",
    ),
    (
        "Scan",
        "Who holds written authorisation for CL-26-0002846?",
        "Authorisation",
        "signed",
    ),
    ("Image", "What mileage appears on CL-26-0002811?", "SV-", "Odometer"),
    ("Image", "When did the impact occur for CL-26-0001886?", "chat", "08:05"),
    ("Image", "Plastic depreciation from 1 January 2027", "20_", "Schedule A"),
    ("Audio", "CL-26-0003158 delay escalation", "helpline", "00:16"),
    (
        "Audio",
        "When was a complaint registered for CL-26-0003158?",
        "helpline",
        "00:16",
    ),
    ("Spreadsheet", "Tier 3 paint per panel labour", "26_", "F2"),
    ("Spreadsheet", "Tier 1 wheel alignment labour", "26_", "D6"),
    ("Word", "Frequency of updates to customers", "04_", "section 6"),
    ("Word", "How do I verify the caller registration number?", "04_", "section 2"),
]
stats = {}
for kind, q, p, l in cases:
    ranks = []
    for mode in [False, True]:
        hits = search(q, mode)
        ranks.append(
            next(
                (
                    i
                    for i, r in enumerate(hits, 1)
                    if r.startswith(p) and l in r.split(", ", 1)[1]
                ),
                6,
            )
        )
    print(q, ranks)
    for k in (kind, "All"):
        row = stats.setdefault(k, [0] * 5)
        for i, v in enumerate(
            [1, ranks[0] == 1, ranks[0] <= 5, ranks[1] == 1, ranks[1] <= 5]
        ):
            row[i] += v
print("| Source | n | Raw @1 | Raw @5 | Enhanced @1 | Enhanced @5 |")
print("|---|---:|---:|---:|---:|---:|")
for k, row in stats.items():
    print("|", k, "|", row[0], "|", " | ".join(f"{v/row[0]:.1%}" for v in row[1:]), "|")
