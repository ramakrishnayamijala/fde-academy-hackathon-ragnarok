"""Offline reviewer queue. No candidate can grant access or amend a rule."""

import argparse, hashlib, json, os, wave
from pathlib import Path
import pymupdf
from rapidocr_onnxruntime import RapidOCR

root = Path(os.environ.get("DATA_DIR", "data")) / "documents"
dest = Path(".work/media")
dest.mkdir(exist_ok=True, parents=True)
parser = argparse.ArgumentParser()
parser.add_argument("--model", help="Local faster-whisper model directory")
args = parser.parse_args()
ocr = RapidOCR(intra_op_num_threads=2, inter_op_num_threads=1)
for p in sorted(root.rglob("*")):
    if not p.is_file() or not (
        p.suffix in (".jpg", ".png", ".wav")
        or (
            p.suffix == ".pdf"
            and ("scan" in p.name or p.name.startswith(("20_", "fax_", "22_")))
        )
    ):
        continue
    digest = hashlib.sha256(p.read_bytes()).hexdigest()
    target = dest / (digest + ".json")
    item = {"file": p.name, "sha256": digest, "candidate": []}
    try:
        if p.suffix == ".wav":
            with wave.open(str(p)) as wav:
                import numpy as np

                if wav.getsampwidth() != 2:
                    raise ValueError("Expected PCM16")
                pcm = (
                    np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2")
                    .reshape(-1, wav.getnchannels())
                    .mean(axis=1)
                    / 32768
                )
                audio = np.interp(
                    np.arange(0, len(pcm), wav.getframerate() / 16000),
                    np.arange(len(pcm)),
                    pcm,
                ).astype("float32")
                item["seconds"] = wav.getnframes() / wav.getframerate()
            if args.model:
                from faster_whisper import WhisperModel

                model = WhisperModel(
                    args.model, device="cpu", compute_type="int8", local_files_only=True
                )
                for s in model.transcribe(audio, language="en")[0]:
                    item["candidate"].append([s.start, s.end, s.text])
        else:

            def recognize(data):
                rows, _ = ocr(data)
                item["candidate"].extend(
                    [text, round(float(score), 3)] for _, text, score in (rows or [])
                )

            if p.suffix == ".pdf":
                with pymupdf.open(p) as doc:
                    for page in doc:
                        recognize(page.get_pixmap(dpi=150).tobytes("png"))
            else:
                recognize(str(p))
    except Exception as err:
        item["error"] = type(err).__name__
    target.write_text(json.dumps(item, ensure_ascii=False), encoding="utf8")
    print(p.name, len(item["candidate"]), item.get("error", ""))
