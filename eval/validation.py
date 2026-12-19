"""Fixed extra validation prompts. Report aggregate ranks without using them to tune."""

import contextlib, io, runpy, sys, statistics
from pathlib import Path
from measure import cases, search

validation = [
    ("What is a policy year?", "15_", "B6"),
    ("How is self ignition treated?", "15_", "C1"),
    ("What damage already existed before commencement?", "15_", "E6"),
    ("Can a relative discuss my claim without written permission?", "15_", "F2"),
    ("What is the discount for claim free years called?", "15_", "G1"),
    ("What is covered by a repair basis settlement?", "15_", "C2"),
    ("Can a voluntary deductible be subtracted after the compulsory one?", "15_", "C6"),
    ("Who appoints the surveyor?", "15_", "F3"),
    ("What is a hydrostatic lock covered under?", "03_", "P1"),
    ("Who deals with liability for third party injuries?", "15_", "D1"),
    ("Can the grievance desk recommend legal action?", "14_", "R4"),
    (
        "Which premium discount attaches to a policyholder instead of their vehicle?",
        "15_",
        "G3",
    ),
]


def evaluate(name, queries, exact=True):
    ranks = []
    for q, p, l in queries:
        ranks.append(
            next(
                (
                    i
                    for i, r in enumerate(search(q), 1)
                    if r.startswith(p)
                    and (
                        r.split(", ", 1)[1] == l if exact else l in r.split(", ", 1)[1]
                    )
                ),
                0,
            )
        )
    print(
        name,
        len(ranks),
        ranks.count(1),
        sum(bool(r) for r in ranks),
        round(statistics.mean(1 / r if r else 0 for r in ranks), 3),
    )


evaluate("original", [(q, p, l) for _, q, p, l in cases[:18]], False)
evaluate("validation", validation)
if __name__ == "__main__" and len(sys.argv) > 1:
    import ast

    tree = ast.parse(Path(sys.argv[1]).read_text(encoding="utf8"))
    evaluate(
        "review",
        ast.literal_eval(
            next(
                n.value
                for n in tree.body
                if isinstance(n, ast.Assign)
                and getattr(n.targets[0], "id", "") == "cases"
            )
        ),
    )
