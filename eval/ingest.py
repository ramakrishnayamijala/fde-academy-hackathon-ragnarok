"""Offline reviewer queue. No candidate can grant access or amend a rule."""

import argparse, hashlib, json, os, wave, re
from difflib import SequenceMatcher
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


def fingerprint(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


model_id = fingerprint(Path(args.model) / "model.bin") if args.model else None
manifest = {}
for p in sorted(root.rglob("*")):
    if not p.is_file() or {"_archive", "21_Other_Insurers"}.intersection(p.parts):
        continue
    suffix = p.suffix.lower()
    if suffix in (".docx", ".xlsx", ".md", ".csv"):
        continue
    digest = fingerprint(p)
    manifest[str(p.relative_to(root))] = digest
    target = dest / (digest + ".json")
    profile = ["auto-v2", model_id if suffix == ".wav" else None]
    if target.exists():
        old = json.loads(target.read_text(encoding="utf8"))
        if (
            old.get("profile") == profile
            and old.get("sha256") == digest
            and not old.get("error")
        ):
            continue
    item = {
        "file": p.name,
        "sha256": digest,
        "candidate": [],
        "profile": profile,
        "status": "review required",
        "origin": "automatic",
    }
    try:
        if suffix == ".wav":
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

            if suffix == ".pdf":
                with pymupdf.open(p) as doc:
                    if doc.needs_pass:
                        raise PermissionError("Restricted")
                    item["pages"] = []
                    for page in doc:
                        layer = page.get_text().strip()
                        info = dict(
                            page=page.number + 1, text=layer, image_only=not layer
                        )
                        item["pages"].append(info)
                        if not layer or page.get_images():
                            start = len(item["candidate"])
                            recognize(page.get_pixmap(dpi=150).tobytes("png"))
                            recognized = " ".join(
                                x[0] for x in item["candidate"][start:]
                            )
                            info.update(ocr=recognized, unreadable=not recognized)
                            if layer:

                                def nums(t):
                                    return set(
                                        re.findall(r"\d[\d,]{4,}", t.replace(",", ""))
                                    )

                                info["number_disagreement"] = sorted(
                                    nums(layer) ^ nums(recognized)
                                )
                                info["conflict"] = (
                                    bool(info["number_disagreement"])
                                    or SequenceMatcher(
                                        None, layer.lower(), recognized.lower()
                                    ).ratio()
                                    < 0.8
                                )
            elif suffix in (".png", ".jpg", ".jpeg"):
                recognize(str(p))
            else:
                item["error"] = "Unsupported format"
    except Exception as err:
        item["error"] = type(err).__name__
    target.write_text(json.dumps(item, ensure_ascii=False), encoding="utf8")
    if item.get("error") or item["candidate"]:
        print(p.name, len(item["candidate"]), item.get("error", ""))
(dest / "manifest.json").write_text(json.dumps(manifest), encoding="utf8")
