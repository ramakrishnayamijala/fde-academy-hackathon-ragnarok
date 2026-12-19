from time import perf_counter as clock
import json, statistics, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
t = clock()
import evidence

print("Index incl imports seconds", round(clock() - t, 3))
from app import connect


def stats(name, values):
    values = sorted(values)
    print(
        name,
        len(values),
        "median/p95/max ms",
        *[
            round(v, 3)
            for v in (
                statistics.median(values),
                values[int(0.95 * len(values) - 0.00001)],
                max(values),
            )
        ]
    )


stats(
    "Official",
    [json.loads(l)["latency_ms"] for l in open("answers.jsonl", encoding="utf8")],
)


def run(i):
    t = clock()
    data = json.dumps(
        dict(
            question="What is payable on CL-26-0004167?",
            user=dict(id="ST-003", role="claims_executive"),
        )
    ).encode()
    r = urllib.request.Request(
        "http://127.0.0.1:8000/ask",
        data=data,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(r, timeout=15) as response:
        assert json.load(response)["value"] == 30900
    return 1000 * (clock() - t)


with ThreadPoolExecutor(4) as pool:
    stats("Concurrent 4", pool.map(run, range(20)))
from measure import cases

times = []
for _, q, *_ in cases:
    t = clock()
    evidence.search(q)
    times.append(1000 * (clock() - t))
stats("Search", times)
with connect() as db:
    times = []
    for i in range(100):
        t = clock()
        db.execute(
            "SELECT status FROM claims WHERE claim_no=?", ("CL-26-0004167",)
        ).fetchone()
        times.append(1000 * (clock() - t))
    stats("SQL", times)
