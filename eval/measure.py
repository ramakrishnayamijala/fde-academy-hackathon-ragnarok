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
extra = """15_|B1|What does insured declared value mean?
15_|B3|Define the compulsory deductible.
15_|B4|How does the voluntary deductible reduce premium?
15_|B7|What counts as a network garage?
15_|B8|Do washers and fasteners count as consumables?
15_|C1|Is damage by lightning covered?
15_|C3|Does depreciation reduce painting labour?
15_|C4A|Consumables ceiling per admissible repair
15_|C7|When is salvage transferred on constructive total loss?
15_|C8|How is the repair settlement rounded?
15_|E1|Loss without a valid driving licence
15_|E2|Driver under influence of alcohol
15_|E3|Vehicles used for hire or speed testing
15_|E5|Mechanical breakdown and wear and tear
15_|F4|Reimbursement when a garage is outside network
15_|F5|Settlement after receiving the last document
15_|F6|When do I need a police report?
15_|G3|Can a bonus transfer after sale of a vehicle?
02_|F1|Reporting window for loss on a policy starting 3 May 2026
01_|Schedule B|Compulsory deductible engine capacity 18 October 2026
03_|N3|Do rejected claims count for Nil Dep?
03_|N4|Age limit to buy the depreciation add-on
03_|N5|Are voluntary deductibles waived with add-on?
14_|R1|Can I raise a grievance at a branch?
14_|R2|Working days to acknowledge a grievance
14_|R3|How quickly must the Grievance Officer respond after escalation?
16_|1.14|Which municipalities count as Metro Cities?
16_|4.6|High use odometer referral before assessment
16_|4.7|Is a night-time loss always physically surveyed?
16_|9.4|May a manager see a full Aadhaar number?
16_|9.5|Requirements for valid written authorisation
16_|11.2|When is a complaint on a recorded call raised?
04_|section 3|What happens to late intimations?
04_|section 5|Who approves constructive total loss?
04_|section 9|Meaning of the status surveyed
04_|section 10|Which system stores assessed parts and payments?
Circular_LS-CL-2025-09|page 1|Helpline opening hours on public holidays
Circular_LS-CL-2026-42|page 1|Claims emailed during system outage
Circular_LS-CL-2026-33|paragraphs|Photo estimate ceiling on 25 September 2026
26_|F2|Tier 3 painting charge per panel"""
for line in extra.splitlines():
    p, l, q = line.split("|")
    kind = (
        "Word"
        if p == "04_"
        else (
            "Spreadsheet" if p == "26_" else "Scan" if l == "paragraphs" else "Text PDF"
        )
    )
    cases.append((kind, q, p, l))

if __name__ == "__main__":
    from evidence import chunks
    from collections import defaultdict
    from statistics import mean

    stats = defaultdict(list)
    for n, (kind, q, p, l) in enumerate(cases):

        def matches(r):
            loc = r.split(", ", 1)[1]
            return r.startswith(p) and (
                loc == l if n >= 18 and l not in ("paragraphs", "F2") else l in loc
            )

        assert any(matches(r) for r in chunks), (p, l)
        ranks = [
            next((i for i, r in enumerate(search(q, mode), 1) if matches(r)), 6)
            for mode in (False, True)
        ]
        for k in (kind, "All", "Original" if n < 18 else "Added"):
            stats[k].append(ranks)
        if ranks[1] > 3:
            print(q, ranks)
    print("| Source | n | Raw @1 | @3 | @5 | MRR@5 | Enhanced @1 | @3 | @5 | MRR@5 |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for k, rows in stats.items():
        values = []
        for ranks in zip(*rows):
            values.extend(f"{mean(r<=cut for r in ranks):.1%}" for cut in (1, 3, 5))
            values.append(f"{mean(1/r if r<=5 else 0 for r in ranks):.3f}")
        print("|", k, "|", len(rows), "|", " | ".join(values), "|")
