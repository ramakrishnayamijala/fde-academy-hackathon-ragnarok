"""Windows launcher. Only terminate a matching recorded LaneSure process tree."""

import os, sys, time, subprocess, json, webbrowser, socket
from pathlib import Path
from urllib.request import urlopen
from importlib.util import find_spec
from statistics import median

root = Path(__file__).resolve().parent
os.chdir(root)
work = root / ".work"
work.mkdir(exist_ok=True)
pid = work / "server.pid"
url = "http://127.0.0.1:8000/"


def healthy():
    try:
        return (
            json.load(urlopen(url + "health", timeout=1))["indexed"] > 0
            and "LaneSure"
            in json.load(urlopen(url + "openapi.json", timeout=2))["info"]["title"]
        )
    except Exception:
        return False


def stop():
    if not pid.exists():
        return
    env = dict(
        os.environ,
        LS_PID=str(int(pid.read_text(encoding="utf-8-sig"))),
        LS_PY=sys.executable,
    )
    subprocess.run(
        [
            "powershell.exe",
            "-NoProfile",
            "-Command",
            """
    $ErrorActionPreference='Stop'
    $p=Get-CimInstance Win32_Process -Filter "ProcessId=$env:LS_PID"
    if(!$p){exit 0}
    if($p.ExecutablePath -ne $env:LS_PY -or $p.CommandLine -notmatch 'app/app.py$'){throw 'Unrecognized process. Refusing to stop it.'}
    Get-CimInstance Win32_Process -Filter "ParentProcessId=$env:LS_PID" | Where-Object {$_.Name -eq 'python.exe' -and $_.CommandLine -match 'app/app.py$'} | ForEach-Object {Stop-Process -Id $_.ProcessId}
    """,
        ],
        env=env,
        check=True,
    )
    time.sleep(1)
    if healthy():
        raise SystemExit("Service still active. Check the original terminal.")
    print("Local server stopped.")


def start():
    if healthy():
        return
    with socket.socket() as s:
        if s.connect_ex(("127.0.0.1", 8000)) == 0:
            raise SystemExit("Port 8000 occupied. No change made.")
    for mod in ("uvicorn", "fastapi", "pymupdf", "docx", "openpyxl", "numpy"):
        if not find_spec(mod):
            raise SystemExit("Missing " + mod + ". Install app/requirements.txt.")
    env = dict(os.environ, OPENBLAS_NUM_THREADS="1")
    env.pop("PORT", None)
    t = time.perf_counter()
    with (work / "service.log").open("ab") as log:
        proc = subprocess.Popen(
            [sys.executable, "app/app.py"],
            env=env,
            creationflags=subprocess.CREATE_NO_WINDOW,
            stdout=log,
            stderr=log,
        )
    pid.write_text(str(proc.pid))
    for _ in range(120):
        if proc.poll() != None:
            break
        if healthy():
            print("Ready in %.2f seconds" % (time.perf_counter() - t))
            return
        time.sleep(0.2)
    raise SystemExit("Startup failed. Check .work/service.log")


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "stop":
        stop()
    else:
        start()
        print(url)
        if mode == "start" and not os.getenv("LANESURE_HEADLESS"):
            webbrowser.open(url)
        if mode == "test":
            for args in [
                ("tools/score.py", "--selftest"),
                ("verify.py",),
                ("eval/overnight.py",),
                ("eval/sprint.py",),
                ("eval/validation.py",),
                ("eval/capture.py",),
                ("eval/visual.py",),
                ("eval/matrix.py",),
                ("eval/upload_browser.py",),
                ("eval/upload_formats.py",),
                ("eval/performance.py",),
            ]:
                subprocess.run([sys.executable, *args], check=True)
            if "110 of 110 points" not in Path("LOCAL_SCORECARD.md").read_text(
                encoding="utf8"
            ):
                raise SystemExit("Check official scorecard")
