# LaneSure AI
### Intelligent Claims Assistant

**FDE Academy Hackathon RAGnarök** · Founding Summit, Goa · 18–19 December 2026 · Hiring partner Algoleap

LaneSure AI helps customers and claims staff check motor insurance records, estimate payments and see the evidence for each decision.

## Live application and project presentation

**[Live Application](https://fde-academy-hackathon-ragnarok-672510983418.asia-south1.run.app)** · **[Watch Project Presentation (8 minutes 12 seconds)](https://drive.google.com/file/d/1iBDfdEce7PRx9Bv0Up1LIqsHie7gXic8/view?usp=sharing)**

**Ram and Bhargav** narrate the slides. [Download the MP4 backup](https://raw.githubusercontent.com/ramakrishnayamijala/fde-academy-hackathon-ragnarok/post-submission-final/presentation/LaneSure-AI-Ram-and-Bhargav.mp4) (24.7 MB).

| Resource | Links |
|---|---|
| Slides | [Download PowerPoint Presentation](presentation/LaneSure_AI_RAGnarok_2026.pptx) · [View Presentation PDF](presentation/LaneSure_AI_RAGnarok_2026.pdf) |
| Evaluation | [Live Evaluation Scorecard](SCORECARD.md) · **110/110** automated points across 44 scenarios and 53 questions |
| API | [API Documentation](https://fde-academy-hackathon-ragnarok-672510983418.asia-south1.run.app/docs) · [Service health](https://fde-academy-hackathon-ragnarok-672510983418.asia-south1.run.app/health) |
| Team | Ram ([@ramakrishnayamijala](https://github.com/ramakrishnayamijala)) and Bhargav Bonthapally ([@bhargav427b](https://github.com/bhargav427b)) · [Contributions](TEAM.md) |

This post-submission branch keeps the live application's plum and champagne interface. It adds corrections for reporting deadlines, towing deductibles and approval status, plus improvements to upload feedback, voice playback and keyboard navigation. The live scorecard covers the previously deployed revision.

![LaneSure AI in Dark mode](screenshots/welcome-1366.png)

Use the status bar to switch between **Dark** and **Light**, or **Compact** and **Comfortable**. A new browser starts in Dark and Comfortable. Both preferences stay in that browser.

[Light workspace](screenshots/light-1366.png) · [Dark workspace](screenshots/welcome-1366.png) · [Compact](screenshots/compact.png) · [Comfortable](screenshots/comfortable.png)

[Claim timeline](screenshots/status-1366.png) · [Payment and evidence](screenshots/payment-1920.png) · [Voice workspace](screenshots/voice-1366.png) · [Claim Explorer](screenshots/explorer-1366.png) · [Policy Library](screenshots/library-1366.png) · [Mobile](screenshots/welcome-390.png)


## Try it

- **Estimate a payment** as claims executive ST-003. Ask “What is payable on CL-26-0003895?” then “Who can approve it?” Compare the item deductions with the scanned regional limit.
- **Check a correction** with “What mileage was recorded for CL-26-0002811?” Ask “Does it need referral?” to follow the manual's threshold.
- **Test privacy** as customer CU-12225. Ask “What is the status of CL-26-0001847?” then request another customer's claim CL-26-0001378.

Select the **paperclip beside the microphone** or open **Document Analysis** to download the synthetic samples. Unzip the files and drag the garage estimate into the chat or browse to attach it. Ask “What is the total repair estimate?” then “How much might LaneSure reimburse?” The first answer comes from the file. The second uses the authorized record. Clear files before changing cases. [Attachment](screenshots/live-chat-attachment.png) · [Cited answer](screenshots/live-chat-citation.png) · [Workflow](screenshots/upload-ready.png) · [Comparison](screenshots/upload-comparison.png)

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

## Public deployment

We deployed our FastAPI service from source with Cloud Build, Artifact Registry and Cloud Run in asia-south1. The Python 3.12 container runs as a non-root user and serves the UI and API on the injected PORT. It reads bundled synthetic evidence and a read-only SQLite database. No external database or paid model is required.

Revision `fde-academy-hackathon-ragnarok-00004-kww` runs with 1 vCPU, 1 GiB memory, a 60-second timeout, request-based billing and zero to one instances. In-memory conversations and temporary files can expire when the instance stops. Use synthetic data only. The public service supports text PDFs, DOCX, XLSX, CSV and TXT. Scans, images and WAV transcription require the local review environment.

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

| Measurement | Result |
|---|---|
| [Live official automated scenarios](SCORECARD.md) · [Local](LOCAL_SCORECARD.md) | 110/110 · 44/44 scenarios · 53 replies |
| [Additional checks](TESTING.md) | 102 local checks plus browser and upload tests |
| [Retrieval](EVALUATION.md) | 41/58 at rank one and 58/58 in the first five on development probes |
| D9 | We simulated browser voice events. The scorer's standard video note does not verify a physical microphone demonstration. D9 remains unverified. |

## Built with

ChatGPT/Codex generated LaneSure-Update.zip during this hackathon after analyzing the organizer’s starter kit, synthetic database, policy documents and published scenarios. The local Codex agent integrated, extended and tested it. Claude Code independently reviewed the implementation and identified generalization weaknesses. The first local baseline already scored 110/110. The [evaluation](EVALUATION.md) separates baseline, tuned and blind results. See [limitations](KNOWN_LIMITATIONS.md).

Python, FastAPI, Uvicorn, SQLite, PyMuPDF, python-docx, openpyxl, NumPy, native HTML/CSS/JavaScript and browser speech APIs. Local review uses RapidOCR and faster-whisper with tiny.en. Playwright runs browser checks. No paid inference or hosted language model. Docker and Cloud Run configuration is included.

[Technical handover](TECHNICAL_HANDOVER.md) · [Product brief](PRD.md) · [Architecture](ARCHITECTURE.md) · [Decisions](DECISIONS.md) · [Deployment](DEPLOYMENT.md) · [Submission](SUBMISSION_CHECKLIST.md)

LaneSure General Insurance and every customer, claim and identifier here are fictional.
