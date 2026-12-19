# LaneSure AI
### Intelligent Claims Assistant

**FDE Academy Hackathon RAGnarök** · Founding Summit, Goa · 18–19 December 2026 · Hiring partner Algoleap

LaneSure AI helps customers and claims staff check motor insurance records, estimate payments and see the evidence for each decision.

| Entry | Access |
|---|---|
| Live assistant and API | Pending deployment. [Local assistant](http://127.0.0.1:8000/) · [Local API](http://127.0.0.1:8000/docs) |
| Video walkthrough | Pending recording · [Nine-minute script](DEMO_SCRIPT.md) |
| Team | Participant details pending |

![LaneSure AI desktop](screenshots/welcome-1366.png)

[Claim timeline](screenshots/status-1366.png) · [Payment and evidence](screenshots/assessment-dark-1920.png) · [Voice workspace](screenshots/voice-1366.png) · [Claim Explorer](screenshots/explorer-1366.png) · [Policy Library](screenshots/library-1366.png) · [Mobile](screenshots/welcome-390.png)

## Try it

- **Estimate a payment** as claims executive ST-003. Ask “What is payable on CL-26-0003895?” then “Who can approve it?” Compare the item deductions with the scanned regional limit.
- **Check a correction** with “What mileage was recorded for CL-26-0002811?” Ask “Does it need referral?” to follow the manual's threshold.
- **Test privacy** as customer CU-12225. Ask “What is the status of CL-26-0001847?” then request another customer's claim CL-26-0001378.

Use **Demo Examples** to open a real question with the indicated demo identity. Claim Explorer supports search, status filters, claim items and estimates. Policy Library searches the issued wording, add-ons and grievance policy. Select a citation to inspect the permitted excerpt.

Use Chrome or Edge on localhost or HTTPS. Press the microphone and ask “How soon must I report a loss?” Voice settings control language, voice, speed, automatic submission and continuous mode. Speech recognition may use a browser vendor service. Only use synthetic data. The identity switcher simulates sign-in and offers no real account protection.

## How it works

```mermaid
flowchart LR
    D[Issued documents and reviewed media] --> I[Clause and event index]
    U[Text or voice] --> A[Validate ID, role and intent]
    A --> X[Decline unsafe request]
    A --> B[(Read-only SQLite)]
    B --> C[Ownership or signed delegation]
    C --> R[Select applicable evidence]
    A --> R
    I --> R
    R --> F[Compute or extract]
    F --> M[Mask and cite]
    M --> V[Chat and optional speech]
```

## Run locally

On the prepared Windows laptop, double-click `START_LANESURE.bat`. Use `STOP_LANESURE.bat` to stop that server or `RUN_TESTS.bat` for the complete local suite. See [testing](TESTING.md) for browser dependencies. Alt+P toggles presentation and Alt+N starts a new conversation.

Use 64-bit Python 3.12 in PowerShell from the repository root. Skip environment creation if already configured.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r app\requirements.txt
.\.venv\Scripts\python.exe app\app.py
```

Open http://127.0.0.1:8000/. In another terminal run `.\.venv\Scripts\python.exe verify.py`. The HTTP contract is `POST /ask`. Visit `/health` for the index and review counts. Set `DATA_DIR` to a folder containing `documents` and `database` before launch to replace the evidence room. Restart after changing evidence. No API key is required.

## Results

| Local measurement | Result |
|---|---|
| [Official automated scenarios](LOCAL_SCORECARD.md) | 110/110 · 44/44 scenarios · 53 replies |
| [Additional checks](TESTING.md) | 12 supplied update checks and 82 additional tests |
| [Retrieval](EVALUATION.md) | 41/58 at rank one and 58/58 in the first five on development probes |
| D9 | Browser events simulated. Hardware demonstration pending |

## Built with

The participant supplied LaneSure-Update.zip, which included an existing FastAPI implementation, reviewed media extracts and evaluation scripts. That baseline already earned 110/110 locally. Subsequent work focused on generalization, verification, interface design, access-scoped views, retrieval and voice. Claude Code independently reviewed the local implementation. See [requirements audit](REQUIREMENTS_TRACEABILITY.md) and [limitations](KNOWN_LIMITATIONS.md).

Python, FastAPI, Uvicorn, SQLite, PyMuPDF, python-docx, openpyxl, NumPy, native HTML/CSS/JavaScript and browser speech APIs. Local review uses RapidOCR and faster-whisper with tiny.en. Playwright runs browser checks. Codex integrated the supplied LaneSure update, implemented changes, ran checks and prepared documentation. No paid inference or hosted language model. Docker and Cloud Run configuration is included.

[Product brief](PRD.md) · [Architecture](ARCHITECTURE.md) · [Decisions](DECISIONS.md) · [Deployment](DEPLOYMENT.md) · [Submission](SUBMISSION_CHECKLIST.md)

LaneSure General Insurance and every customer, claim and identifier here are fictional.
