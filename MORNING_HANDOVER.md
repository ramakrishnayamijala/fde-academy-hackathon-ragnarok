# Morning handover · 19 December 2026

**Deadline 9 AM IST.** Local demo [http://127.0.0.1:8000](http://127.0.0.1:8000) · [API](http://127.0.0.1:8000/docs) · [Health](http://127.0.0.1:8000/health)

## Immediate actions in order

1. **GitHub publication remains blocked.** No signed-in GitHub CLI account, no origin, no verified public repository URL. The midnight milestone has passed. Notify organizers immediately. Run the first command below and tell Codex once signed in. The overnight publication watcher was cancelled when external tasks were deferred. Submit the verified public link via the event's WhatsApp form.
2. **Cloud Run remains blocked.** Sign in with the second command and provide a project ID, authorization and confirmed free coverage, including build and storage. No billing changes or resources were created. [Deployment](DEPLOYMENT.md) has exact commands for asia-south1 and live checks.
3. After deployment run the original scorer through verify.py with the real HTTPS base URL. Inspect the generated SCORECARD.md. LOCAL_SCORECARD.md is local only. Update README with public service, API, video and real participant details. Complete TEAM.md for a pair.
4. Rehearse now. Record an 8–10 minute English screen walkthrough on the live service using [DEMO_SCRIPT.md](DEMO_SCRIPT.md). Capture real microphone input, audible output and visible F1 citation. Publish a viewable video, check it signed out, push the final links and verify public main before 9 AM. Keep the service up until 11 AM.

~~~powershell
gh auth login --hostname github.com --git-protocol https --web
gcloud.cmd auth login
~~~

Do not share tokens or device codes. If the CLI is missing in the current terminal, reopen PowerShell.

## Local verification

- Clean restart succeeded. The full Windows test launcher passed. [Official local score](LOCAL_SCORECARD.md) is 110/110 across 44 scenarios and 53 replies. Median 16 ms, P95 33 ms, maximum 117 ms.
- All 102 additional checks and 24 viewport/theme/density combinations passed. Review questions improved from 75 to 103 out of 104 after fixes. Historical eligibility for G-101 in June remains unverified.
- On 58 development probes, recall@1/3/5 is 70.7% / 93.1% / 100%, MRR@5 0.823. The original 18 retain 88.9% / 100% at one and five. The independent pre-fix sample reached 18/24 at five and 24/24 after tuning. Fresh blind answers scored 6/10 before inspection.
- Physical voice, public deployment, live scoring and video are pending. Local Docker engine was unavailable. [Known limitations](KNOWN_LIMITATIONS.md) and [technical handover](TECHNICAL_HANDOVER.md).

## How it works

FastAPI checks simulated identity and ownership before returning claim information. SQLite is read-only. Contract dates, add-ons and circulars determine applicable clauses. Document search combines BM25, local latent semantic ranking and authority metadata. Exact arithmetic handles replacement costs, depreciation, labour and deductibles. Local RapidOCR and faster-whisper produce offline review candidates. At runtime reviewed media require matching file hashes. No generative LLM is used.

Overnight work added the chat interface, persistent themes and density, evidence trail, conflict cards, case history, staff deductible simulation and presentation mode. Morning fixes covered version, date, count, ambiguous garage, survey and follow-up handling. Local branch overnight-baseline preserves the earlier working state. Final updates include temporary uploads, Light and Dark modes, Rose and Teal accents and manual-based regional membership. Review files remain local only.

## Recording cues

Press Alt+P for presentation and Alt+N for a fresh chat. Use Demo Examples to switch to the matching synthetic identity.

- Ask aloud “How soon must I report a loss?” Open F1 and let the answer finish.
- Show a customer privacy refusal. Return to executive ST-003.
- Ask “What is the mileage on CL-26-0002811?” then “Does it require referral?”
- Ask “What is payable on CL-26-0003895?” then “Who can approve it?” Expand the calculation and compare the signed regional circular.
- Use Document conflict to show the FAQ discrepancy. Only demonstrate the hypothetical deductible with staff access.

## Restart from the project folder

~~~powershell
.\STOP_LANESURE.bat
.\START_LANESURE.bat
.\RUN_TESTS.bat
~~~

The stop command targets the project launcher. Start checks for an existing healthy server. The full suite refreshes local screenshots and latency measurements.
