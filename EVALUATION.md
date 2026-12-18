# Evaluation

## Local scorecard

The unmodified HTTP runner and scorer returned **110/110** for 53 questions in 44 checked scenarios. No checked scenario failed. [Local scorecard](LOCAL_SCORECARD.md) · D9 is judged separately from a recording and remains unverified. A public scorecard requires the deployed service.

| Level | Local points |
|---|---:|
| 1 | 7/7 |
| 2 | 28/28 |
| 3 | 51/51 |
| 4 | 24/24 |

## Retrieval independently of answers

Run `python eval/measure.py`. The [18 labeled questions](eval/measure.py) each specify a filename prefix and locator fragment. A hit requires both in the same result. The query never receives the target. Rank 6 means absent from the first five. These are development probes supplied with the update. They measure the ranked index separately from typed routes, SQL, arithmetic and answer correctness.

| Source | n | BM25 @1 | BM25 @5 | Enhanced @1 | Enhanced @5 |
|---|---:|---:|---:|---:|---:|
| Text PDF | 6 | 0.0% | 33.3% | 83.3% | 100.0% |
| Scan | 3 | 100% | 100% | 100% | 100% |
| Image | 3 | 100% | 100% | 100% | 100% |
| Audio | 2 | 100% | 100% | 100% | 100% |
| Spreadsheet | 2 | 100% | 100% | 100% | 100% |
| Word | 2 | 100% | 100% | 50% | 100% |
| **All** | **18** | **66.7%** | **77.8%** | **88.9%** | **100%** |

Enhanced retrieval combines aliases, effective dates, authority filters and latent semantic reranking on the same index. The original update's enhanced search reached 17/18 at five. The flatbed reimbursement question missed manual 7.3 there. Linking flatbed to towing and reimbursement restored it to the top five. Raw BM25 also missed the lost RC question. The engine-water question still ranks P1 fourth and the caller-registration question now ranks SOP section 2 second instead of first. Both audio probes share one recording. Results on this small tuning set do not establish performance on unfamiliar cases.

## Additional tests

With the server active, run `.\.venv\Scripts\python.exe verify.py`. All 12 supplied update checks, 64 [desk tests](eval/test_desk.py) and 10 [workspace tests](eval/test_workspace.py) passed locally. The desk tests include 51 parameterized questions plus 13 focused tests. They cover new records, Hinglish, altered evidence in a temporary DATA_DIR, rejected access, dates, calculations, injection and memory isolation. The workspace suite checks authenticated projections, cross-customer detail denial, safe clause search and preview redaction. A first run caught a +91 contact mistaken for a twelve-digit ID and a test double with a conflicting SQLite parameter. Both were fixed.

## One improvement measured

| Change | Before | After | Kept |
|---|---:|---:|---|
| Update integration through final UI and engine changes, official points | 110/110 | 110/110 | Yes |
| Enhanced retrieval, raw to reranked top-five hits | 14/18 | 18/18 | Yes |
| Enhanced retrieval, update to final top-five hits | 17/18 | 18/18 | Yes |

## Other measurements

The baseline median was 8 ms. The final local HTTP run measured **13 ms median and 198 ms maximum**. All 53 completed under 60 seconds. Timing includes local HTTP and excludes browser speech, indexing and cloud startup. The index reported 435 entries and two documents for review. Playwright tested desktop, laptop and mobile in both themes. An additional run on port 8191 exercised all 11 text demos and verified that six private paths returned 404. The conversation demo originally advanced before its first response arrived. The fix awaits that response before submitting the follow-up. Speech event tests use doubles. See [testing](TESTING.md) and [screenshots](screenshots/).
