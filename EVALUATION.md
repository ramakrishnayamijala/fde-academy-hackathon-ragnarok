# Evaluation · 19 December 2026

## Automated score

[Local scorecard](LOCAL_SCORECARD.md) · **110/110** on the original 53 HTTP questions across 44 scenarios. Level scores were 7/7, 28/28, 51/51 and 24/24. No checked scenario failed. D9 requires a separate recording. Live results are pending.

## Retrieval independent of answer generation

Run **python eval/measure.py**. Each [probe](eval/measure.py) identifies a deciding filename prefix and locator. A match needs both on the same result. Recall is the fraction found by each rank. MRR@5 gives zero to misses and averages reciprocal ranks. Raw uses BM25. Enhanced adds aliases, version and authority filters, and a 64-dimensional latent semantic reranker on the same index.

| Source | n | Raw @1 | @3 | @5 | MRR@5 | Enhanced @1 | @3 | @5 | MRR@5 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Text PDF | 40 | 25.0% | 70.0% | 75.0% | 0.421 | 70.0% | 92.5% | 100.0% | 0.818 |
| All | 58 | 43.1% | 77.6% | 81.0% | 0.563 | 70.7% | 93.1% | 100.0% | 0.823 |
| Original | 18 | 66.7% | 77.8% | 77.8% | 0.704 | 88.9% | 94.4% | 100.0% | 0.931 |
| Scan | 4 | 100.0% | 100.0% | 100.0% | 1.000 | 100.0% | 100.0% | 100.0% | 1.000 |
| Image | 3 | 100.0% | 100.0% | 100.0% | 1.000 | 100.0% | 100.0% | 100.0% | 1.000 |
| Audio | 2 | 100.0% | 100.0% | 100.0% | 1.000 | 100.0% | 100.0% | 100.0% | 1.000 |
| Spreadsheet | 3 | 100.0% | 100.0% | 100.0% | 1.000 | 100.0% | 100.0% | 100.0% | 1.000 |
| Word | 6 | 50.0% | 83.3% | 83.3% | 0.639 | 16.7% | 83.3% | 100.0% | 0.506 |
| Added | 40 | 32.5% | 77.5% | 82.5% | 0.500 | 62.5% | 92.5% | 100.0% | 0.775 |

The first 18 probes are retained from the update. Another 40 exercise exclusions, dates, complaint timelines, survey rules and other operational language. These are development probes. The raw flatbed question missed manual 7.3 in five results and reached first place after expansion. The engine water question still returns P1 fourth. The original caller-verification prompt slipped from first to second. Both audio probes use one recording.

## Changes measured

| Change | Before | After | Kept |
|---|---:|---:|---|
| Full application, official points | 110/110 | 110/110 | Yes |
| Raw to enhanced search, hits in first five | 47/58 | 58/58 | Yes |
| Update to final search on original 18 at five | 17/18 | 18/18 | Yes |
| Independent reviewer questions before and after fixes | 75/104 | 103/104 | Yes |

Claude Code independently measured 18/24 at five on its own retrieval probes before the final fixes. This was a separate set. The 104-question review rerun followed inspection of failures, so it measures regression repair and is no longer blind. One historical garage probe remained unresolved. The desk returned not_found for G-101 on 1 June 2026 because a November snapshot alone cannot establish June status. Review inputs and outputs stay local.

## Local tests and performance

Run **RUN_TESTS.bat** on the configured Windows laptop. All 94 additional checks passed, including 12 update checks, 64 desk tests, 10 access and projection tests and 8 regression tests. They exercise altered evidence in a temporary DATA_DIR, identities, injection, date boundaries, monetary rules, simulation and follow-ups. Chromium passed all six screen sizes across both themes and both densities. Speech callbacks were simulated. Hardware remains unverified.

| Measurement | Median | P95 | Maximum |
|---|---:|---:|---:|
| Official requests, 53 | 11 ms | 29 ms | 106 ms |
| 20 estimates with four client threads | 20.6 ms | 193.8 ms | 259.7 ms |
| Search, 58 | 1.13 ms | 2.12 ms | 3.08 ms |
| SQLite status lookup, 100 warm queries | 0.073 ms | 0.105 ms | 1.132 ms |

Time to healthy service was 2.98 seconds. Evidence import and indexing in the separate benchmark took 1.284 seconds. Server working set was approximately 110 MiB. Local timings exclude cloud cold starts, speech and offline media review. See [tests](TESTING.md).
