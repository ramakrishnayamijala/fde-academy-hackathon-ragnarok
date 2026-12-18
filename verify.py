"""Run from the project root. A live URL generates the required submission scorecard."""

import subprocess, sys
from urllib.parse import urlparse
from pathlib import Path

base = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://127.0.0.1:8000"
base = base.removesuffix("/ask")
u = urlparse(base)
local = u.hostname in ("localhost", "127.0.0.1", "::1")
if not local and (
    u.scheme != "https" or not u.hostname or u.path or u.query or u.fragment
):
    raise SystemExit("Use the HTTPS base URL of your deployment.")


def run(*args):
    subprocess.run([sys.executable, *args], check=True)


run(
    "tools/runner.py",
    "--url",
    base + "/ask",
    "--questions",
    "scenarios/questions.jsonl",
    "--out",
    "answers.jsonl",
)
run("tools/score.py", "--scorecard", "LOCAL_SCORECARD.md" if local else "SCORECARD.md")
run("eval/check.py")
run("eval/test_desk.py")
run("eval/test_workspace.py")
run("eval/measure.py")
