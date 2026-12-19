# LaneSure AI architecture

The optional preview path calls authority.py for conflicts based on the actual cited clauses. The workspace endpoints expose bounded record projections, version comparisons and a staff-only voluntary deductible simulation. Simulation uses an in-memory copy of the record with the same payout function. The editorial UI stores theme and density preferences locally. It does not persist conversations in browser storage.

FastAPI serves one static client and read-only JSON endpoints. SQLite supplies individual facts. A local clause index supplies rules. The response writer computes or extracts an answer without calling a hosted model.

```mermaid
flowchart LR
    PDF[PDF, Word, bulletins] --> C[Clauses, sections, events]
    X[Workbooks] --> C
    A[Scans, photos, WAV] --> O[Local OCR and transcription]
    O --> H[Review and SHA-256 binding]
    H --> C
    C --> I[BM25 and latent semantic index]
    U[Chat or voice] --> G[Validate principal and scope]
    G --> S[(Read-only SQLite)]
    S --> R[Resolve claim and applicable wording]
    G --> R
    I --> R
    R --> P[Rules and calculations]
    P --> M[Mask and cite]
    M --> U
```

## Evidence lifecycle

- `app/evidence.py` resolves `DATA_DIR` once, skips the archive and other insurers, and splits issued PDFs at clause, schedule, numbered section and endorsement boundaries. References pair filename and locator. The SOP uses numbered paragraphs. Word XML insertions and deletions stay separate from the issued text.
- The network workbook provides a dated snapshot. Effective bulletin changes and corrections supply the other events. The labour card accepts a specific ROUND multiplication pattern using the hidden multiplier sheet. Unrecognized expressions are never executed.
- `eval/ingest.py` renders image pages with PyMuPDF, runs RapidOCR and decodes PCM audio for local faster-whisper. Candidates under ignored `.work/media` have no runtime authority. The update's reviewed extracts and the additional scan of circular 33 are matched by SHA-256 at startup. Recheck the signed image, handwriting corrections, recording dates and identifiers before replacing an extract. Restart on changes. A broken audit and illegible fax require new copies.
- A verified manager request alone opens the protected SIU PDF with the authorized ticket credential decoded from the export. Neither the credential nor raw findings enter search or previews. Raw approval emails, FAQ, marketing copy and call scripts cannot set contractual values.
- BM25 uses term frequency, inverse document frequency and length normalization. A domain vocabulary maps terms such as flatbed to towing. A 64-dimensional projection of local TF-IDF vectors supplies latent semantic similarity. Metadata filters and authority weights rerank results. Undated regional searches can surface historical notices. The rules engine separately checks dates and scope before applying relief.
- Typed routes resolve clauses by key. For towing, manual 7.3 links to the Metro definition and the dated endorsement register. For a repair, the policy start picks A1/A2, then C3–C8, Schedules A/B and relevant add-ons determine the amount. The application never loads the evaluation fixtures.

## Request workflow

```mermaid
flowchart TD
    Q[Question and simulated identity] --> V{Valid ID and permitted intent?}
    V -->|No| F[Refuse]
    V -->|Yes| D{Personal record?}
    D -->|Yes| A{Owner, scoped delegate or verified staff?}
    A -->|No| F
    A -->|Yes| T[Query and resolve applicable evidence]
    D -->|No| T
    T --> E{Sufficient evidence?}
    E -->|No| N[Clarify or return not_found]
    E -->|Yes| P[Extract facts or calculate]
    P --> C[Authorized answer and citation projections]
```

`app/rules.py` counts completed months, excludes rejected prior claims, applies part depreciation only on replacements, tests the strict total-loss threshold and rounds the final repair assessment once. Total losses use IDV less both deductibles. Nil Dep on an apparently over-age car prompts human verification. Regional authority uses loss city as a desk proxy because no claim desk field exists.

`app/app.py` handles role checks, intent, scoped delegation, response filtering and conversation memory. Identity, role and conversation ID scope the last record or material for 30 minutes in one process. `app/workspace.py` limits claim projections and policy-library excerpts. The original API remains available. The UI requests optional previews through the same authenticated question handler. No document directory is served.

## Voice

The browser converts en-IN or hi-IN speech to editable text, checks digit groups, waits for recognition to end and sends the normal request. Speech synthesis receives only the visible answer. A local Web Audio analyser draws the microphone level during voice mode when permitted. A completed utterance can restart listening with explicit hands-free consent. Stop, account switches and page hiding cancel active audio. Hindi recognition depends on browser support and replies are English. No voice recording is saved by the backend.

## Limits

Intent coverage is bounded. Novel document formats, missing dates, regional exceptions and unreadable sources need review. Reusing a demo staff ID is possible by design. Production requires real identity, authenticated sessions, an audit trail, retention controls, source versioning and expert review.
