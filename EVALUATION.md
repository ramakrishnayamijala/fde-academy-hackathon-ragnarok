# Evaluation · 19 December 2026

The post-submission build scored **110/110** locally on all 53 requests with the original runner and scorer. All 78 tests in `test_desk`, `test_workspace` and `test_intents` passed. Browser checks covered both themes and densities, uploads and simulated voice events. We added targeted regression tests for reporting dates, towing deductibles and approval status after independent review. These cases are now tuned tests. The historical blind and live results below remain unchanged.

## Automated score

[Local scorecard](LOCAL_SCORECARD.md) · **110/110** on the original 53 HTTP questions across 44 scenarios. Level scores were 7/7, 28/28, 51/51 and 24/24. No checked scenario failed. D9 requires a separate recording. The [live scorecard](SCORECARD.md) also records **110/110**. On 19 December we ran the unmodified tools/runner.py against [the public endpoint](https://fde-academy-hackathon-ragnarok-672510983418.asia-south1.run.app/ask) with scenarios/questions.jsonl. All 53 requests returned in 12 seconds on revision `fde-academy-hackathon-ragnarok-00004-kww`. The original tools/score.py marked 44/44 scenarios handled. Public Chromium checks verified the payment breakdown, citations, synthetic PDF upload and deletion, and simulated voice events. D9 still requires physical audio.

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

## Blind results and later regression checks

**Latest independent audit, separate from the official scenarios.** Claude Code measured 32/53 correct on fresh prompts (60.4%). Two answers were confidently wrong and 19 abstained or requested clarification. The reviewer reported no privacy leaks in that set. These 53 prompts differ from the official 53. The official score measures published scenarios.

Claude Code measured **6/10 on ten fresh blind questions**. After inspecting the four misses, we normalized approval, survey, progress and notification language. The same prompts now return approval authority, filtered remarks, claim stage and v4 F1’s 48-hour limit. This rerun is a development check. Claude Code subsequently scored the repeated set at 10/10 after tuning.

The earlier 104-question set was reproduced against the baseline checkpoint and rerun after fixes. **103/104 is tuned regression performance**. The remaining disagreement concerns G-101 before the first available dated register. The assistant declined to infer eligibility from a later snapshot.

| Retrieval set | Recall@1 before → after | Recall@5 before → after | MRR@5 before → after |
|---|---|---|---|
| Original 18, final tuning pass | 16/18 → 16/18 | 18/18 → 18/18 | 0.931 → 0.931 |
| Reviewer 24, initially independent | 9/24 → 12/24 | 18/24 → 24/24 | 0.531 → 0.712 |
| Additional 12, withheld from tuning | 10/12 → 10/12 | 11/12 → 11/12 | 0.875 → 0.875 |

The reviewer’s original independent Recall@5 was **75%**. After inspecting misses, we expanded terms for notification, consumables, write-offs, complaints, prevailing wording and delegation. The later 24/24 is tuned. The 12 fixed validation examples are locally authored. The 58 development probes above overlap the original 18. These sets should not be pooled.

The independent financial implementation matched all 815 stored amounts and all 1,097 computable estimates within ₹1. The other 53 of 1,150 were not computable. Enforcing the five-year N4 condition separately changes 32 outcomes. Estimates honor the recorded add-on. Verify eligibility manually.

ChatGPT/Codex generated the initial implementation from the organizer kit during this event. Local Codex extended it. Claude Code reviewed it independently. Runtime media facts in the original evidence room use manually reviewed SHA-256-bound extracts. Local OCR and audio transcription supply review candidates. Temporary upload extraction does not amend verified records.

## Local tests and performance

Run **RUN_TESTS.bat** on the configured Windows laptop. All 102 additional checks passed, including 12 update checks, 64 desk tests, 10 access and projection tests and 16 regression tests. They exercise altered evidence in a temporary DATA_DIR, identities, injection, date boundaries, monetary rules, simulation and follow-ups. Chromium passed all six screen sizes with Dark and Light themes in Compact and Comfortable density (24 combinations). Speech callbacks were simulated. Hardware remains unverified.

| Measurement | Median | P95 | Maximum |
|---|---:|---:|---:|
| Official requests, 53 | 16 ms | 33 ms | 112 ms |
| 20 estimates with four client threads | 29.784 ms | 142.164 ms | 194.853 ms |
| Search, 58 | 0.812 ms | 2.338 ms | 2.551 ms |
| SQLite status lookup, 100 warm queries | 0.071 ms | 0.100 ms | 0.613 ms |

A previous clean start reached health in 2.50 seconds. Evidence import and indexing in the final benchmark took 0.798 seconds. An earlier server working set measurement was approximately 110 MiB. Local timings exclude cloud cold starts, speech and offline media review. See [tests](TESTING.md).
