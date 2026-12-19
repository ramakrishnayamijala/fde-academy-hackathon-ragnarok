# Technical handover

| File | Responsibility |
|---|---|
| app/app.py | FastAPI, ID and role verification, scoped short-term memory, intent routing, date and ownership checks, delegation and manager-only SIU lookup |
| app/evidence.py | Startup ingestion, clause index, date parsing, BM25 and 64-dimensional latent semantic reranking, workbook calculations and garage events |
| app/reviewed.json | Eight curated extracts with SHA-256 checks. If the file changes, review it again before use |
| app/authority.py | Detect selected contradictory claims by comparing cited wording with FAQ, marketing language, scan text and amendments |
| app/rules.py | Parts, completed months, previous claims, depreciation, exclusions, total loss, rupee rounding and authority |
| app/workspace.py | Authorized claim and library projections, preview filtering, hypothetical deductible calculations |
| app/index.html | Static shell for three panels, dialogs and voice controls |
| app/static/chat.js | Identity reset, conversations, request cancellation, copy, safe text rendering |
| app/static/desk.js | Navigation, disclosure chips, timeline, review panel, demonstration examples and microphone analyser |
| app/static/editorial.js | Status, local theme and density preferences, panel resizing, presentation, print, version comparison, speech pause and simulation |
| app/static/voice.js | Recognition, final transcript confirmation, ID normalization, Indian number speech and loop control |
| app/static/style.css, desk.css, editorial.css | Base layout, workspace and responsive desk styling |
| local.py and Windows launchers | Validate project process before stop, health-check startup and run tests |
| eval/ingest.py | Offline OCR and speech candidates. Originals require human validation |
| eval/check.py, test_desk.py, test_workspace.py, overnight.py | Answer, mutation, privacy, follow-up and simulation regressions |
| eval/capture.py, visual.py, matrix.py | Chromium checks, simulated speech callbacks and responsive screenshots |
| eval/measure.py, performance.py | Retrieval probes and local timings |
| verify.py | Calls the original HTTP runner and scorer. A remote HTTPS base URL produces SCORECARD.md |

See [architecture](ARCHITECTURE.md), [measured results](EVALUATION.md), [limitations](KNOWN_LIMITATIONS.md) and [deployment](DEPLOYMENT.md). No user data is sent to an external language model. Browser speech depends on provider capabilities.
