# Verification

On this laptop use `RUN_TESTS.bat`. It checks or starts the local server, runs the scorer self-test, verify.py, the desk, access, regression, upload and routing checks, browser scripts, the viewport matrix and performance probes. Windows launchers use local.py and the project's virtual environment. Set LANESURE_HEADLESS=1 to suppress browser opening. The browser suite needs the Chromium installation below.

Run in PowerShell at the repository root with the server on port 8000.

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py -m pip install -r eval/requirements.txt
& $py -m playwright install chromium
& $py -m pip check
& $py tools/score.py --selftest
& $py verify.py
& $py eval/capture.py
& $py eval/visual.py
```

The unmodified scoring path, also used by verify.py, is

```powershell
& $py tools/runner.py --url http://127.0.0.1:8000/ask --questions scenarios/questions.jsonl --out answers.jsonl
& $py tools/score.py --scorecard LOCAL_SCORECARD.md
```

Check the reported points after each run. The scorer can exit successfully even when points are lost. Only the HTTP runner targets the supplied service. Additional probes and retrieval tests run in process.

The upload browser suite exercises the local server with synthetic samples from demo_documents. Run `python eval/upload_formats.py --ocr` for optional local OCR and WAV tests with the review dependencies and local model. Files and outputs stay on this laptop.

## Media review

```powershell
& $py -c "from faster_whisper.utils import download_model; download_model('tiny.en',output_dir='.work/whisper')"
& $py eval/ingest.py --model .work/whisper
```

This downloads a public model once. Inspect private local candidates against the source before updating reviewed fields. The run recovered the call's 9 December registration date. OCR returned fragments even for the illegible fax. The damaged PDF raised FileDataError. Neither is evidence for an answer.

## Browser and voice checks

Playwright Chromium exercises chat, role resets, citations, claim and policy search, file drops, both themes and both density settings at six viewport sizes from 390 to 1920 pixels. The speech test substitutes recognition and synthesis callbacks to check identifier normalization, denied permissions, silence, currency, loop control and mute. Screenshots in `screenshots/` show the running application. The original update screenshots document the baseline.

For D9, use the public HTTPS page in Chrome with a real microphone and speakers. Open Voice Assistant, permit the microphone, ask about the reporting window and wait for speech with the F1 source visible. Check playback and silence, then test Stop and the mute control. Verify that hands-free mode listens only after the response ends. Record one uninterrupted successful question and spoken reply with citations. Hardware verification is still outstanding.
