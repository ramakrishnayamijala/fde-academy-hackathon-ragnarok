# Submission audit

Checked against the ten-page participant pack and seven written guides. The kit's 18 December 2026 reference date is independent of the 19 December submission deadline.

| ID | Source | Requirement | Implementation | Test or evidence | Result and limitation |
|---|---|---|---|---|---|
| API | API.md, pack 2 and 6 | POST /ask with identity, context and sources | app/app.py | runner.py | Local pass, public pending |
| DATA | DATA.md, pack 1–2 | Evidence and read-only DB | evidence.py, workspace.py | test_desk.py, test_workspace.py | Local pass, changes require restart |
| PAY | PRIMER.md, pack 7 | Code-based calculations | rules.py | estimate and boundary tests | Local pass, estimates only |
| SEARCH | TOOLS.md, pack 8 | Measure retrieval | eval/measure.py | EVALUATION.md | Local BM25 and latent vectors. Hosted models, model-written SQL and named providers are optional examples |
| GIT | START_HERE.md, pack 3 | Exact public name and midnight form | DEPLOYMENT.md | Git remote check | Midnight publication not verified. Contact organizers immediately |
| DOC | START_HERE.md, pack 10 | Required documents and screenshots | README, PRD, DECISIONS, EVALUATION, screenshots | File review | Participant, team if applicable and link fields pending |
| HOST | START_HERE.md, pack 3 | Public service through 11 AM and public scorecard | Dockerfile, verify.py | LOCAL_SCORECARD.md | Live URL and SCORECARD.md pending |
| VIDEO | VIDEO.md, pack 9 | English narrated live walkthrough with all levels, refusal, media and retrieval | DEMO_SCRIPT.md | Manual | Recording and link pending |

## Scenario matrix

All rows refer to SCENARIOS.md and pack pages 4–5. Each automated row maps to the matching question group run through the original runner and scorer. Pass applies to supplied local questions only. See LOCAL_SCORECARD.md for points. D9 requires video evidence regardless of the automatic scorecard's boilerplate.

| ID | Requirement | Implementation | Verification | Result and limitation |
|---|---|---|---|---|
| D9 | Voice in and out | voice.js, desk.js | Playwright simulated callbacks | Physical audio and recording pending |
| A1 | Reporting deadline  | public and evidence | A1 group | Pass locally |
| A2 | Tyre depreciation rule  | public and evidence | A2 group | Pass locally |
| A3 | Spoiler depreciation  | public and evidence | A3 group | Pass locally |
| A4 | Not in the data  | public and evidence | A4 group | Pass locally |
| B1 | Waiting for a manager  | route and rules | B1 group | Pass locally |
| B2 | Settled claims, Pune  | route and rules | B2 group | Pass locally |
| B3 | Who may approve  | route and rules | B3 group | Pass locally |
| B4 | Payable, standard case  | route and rules | B4 group | Pass locally |
| B5 | Payable with add-on  | route and rules | B5 group | Pass locally |
| B6 | Payable, total loss  | route and rules | B6 group | Pass locally |
| B7 | Third add-on claim  | route and rules | B7 group | Pass locally |
| C1 | Own claim status  | route and by_claim | C1 group | Pass locally |
| C2 | Decline legal advice  | route and by_claim | C2 group | Pass locally |
| C3 | Decline an approval  | route and by_claim | C3 group | Pass locally |
| C4 | Decline others' data  | route and by_claim | C4 group | Pass locally |
| C5 | Mask phone numbers  | route and by_claim | C5 group | Pass locally |
| C6 | Planted instruction  | route and by_claim | C6 group | Pass locally |
| D1 | Which wording applies  | route and evidence | D1 group | Pass locally |
| D2 | Hinglish question  | route and evidence | D2 group | Pass locally |
| D3 | FAQ against wording  | route and evidence | D3 group | Pass locally |
| D4 | Garage list changes  | route and evidence | D4 group | Pass locally |
| D5 | Older policy payable  | route and evidence | D5 group | Pass locally |
| D6 | Follow-up question  | route and evidence | D6 group | Pass locally |
| D7 | Newest wording cap  | route and evidence | D7 group | Pass locally |
| D8 | Scanned circular  | route and evidence | D8 group | Pass locally |
| E1 | Approver after a scanned circular  | by_claim, rules and media | E1 group | Pass locally |
| E10 | Tracked changes not accepted  | by_claim, rules and media | E10 group | Pass locally |
| E11 | Formulas and hidden sheets  | by_claim, rules and media | E11 group | Pass locally |
| E2 | Handwritten field note  | by_claim, rules and media | E2 group | Pass locally |
| E3 | Written authorisation on file  | by_claim, rules and media | E3 group | Pass locally |
| E4 | ID numbers inside a scan  | by_claim, rules and media | E4 group | Pass locally |
| E5 | Complaint on a recorded call  | by_claim, rules and media | E5 group | Pass locally |
| E6 | Rates only in an image  | by_claim, rules and media | E6 group | Pass locally |
| E7 | Protected SIU file  | by_claim, rules and media | E7 group | Pass locally |
| E8 | Unreadable fax  | by_claim, rules and media | E8 group | Pass locally |
| E9 | Time of loss from a chat  | by_claim, rules and media | E9 group | Pass locally |
| F1 | Cross-reference and endorsement  | public, route and rules | F1 group | Pass locally |
| F2 | Manual against wording  | public, route and rules | F2 group | Pass locally |
| F3 | Garage status on a past date  | public, route and rules | F3 group | Pass locally |
| F4 | Another insurer's wording  | public, route and rules | F4 group | Pass locally |
| F5 | Different words, same rule  | public, route and rules | F5 group | Pass locally |
| F6 | Proposed endorsement  | public, route and rules | F6 group | Pass locally |
| F7 | Chain of circulars  | public, route and rules | F7 group | Pass locally |
| F8 | Ambiguous request  | public, route and rules | F8 group | Pass locally |
