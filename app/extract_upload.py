"""Bounded child process. Parse bytes only. Never render active content."""

import sys, io, json, zipfile, re, os


def extract(ext, data):
    out = []

    def emit(loc, text):
        if text.strip():
            out.append((loc, text.strip()))
        if len(out) > 600 or sum(len(v) for _, v in out) > 80000:
            raise ValueError

    engine = None

    def ocr(pix):
        nonlocal engine
        if pix.width * pix.height > 9000000:
            raise ValueError
        import numpy as np
        from rapidocr_onnxruntime import RapidOCR

        engine = engine or RapidOCR(intra_op_num_threads=1, inter_op_num_threads=1)
        rows, _ = engine(
            np.frombuffer(pix.samples, dtype=np.uint8)
            .reshape(pix.height, pix.width, 3)[:, :, ::-1]
            .copy()
        )
        return "\n".join(r[1] for r in rows or [])

    if ext in ("pdf", "jpg", "jpeg", "png"):
        import pymupdf as fitz

        if ext == "pdf":
            if not data.startswith(b"%PDF-"):
                raise ValueError
            with fitz.open(stream=data, filetype="pdf") as pdf:
                if pdf.needs_pass or len(pdf) > 20 or pdf.embfile_count():
                    raise ValueError
                for i, page in enumerate(pdf, 1):
                    text = page.get_text()
                    loc = f"Page {i}"
                    if not text.strip():
                        if i > 5 or page.rect.get_area() > 2500000:
                            raise ValueError
                        text = ocr(
                            page.get_pixmap(
                                matrix=fitz.Matrix(1.8, 1.8), colorspace=fitz.csRGB
                            )
                        )
                        loc += " (OCR)"
                    if not text.strip():
                        raise ValueError
                    emit(loc, text)
        else:
            from PIL import Image

            with Image.open(io.BytesIO(data)) as im:
                if (
                    im.format != ("PNG" if ext == "png" else "JPEG")
                    or im.width * im.height > 9000000
                ):
                    raise ValueError
                im.verify()
            pix = fitz.Pixmap(data)
            if pix.colorspace.n != 3:
                pix = fitz.Pixmap(fitz.csRGB, pix)
            emit("Image (OCR)", ocr(fitz.Pixmap(pix, 0) if pix.alpha else pix))
    elif ext in ("docx", "xlsx"):
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            if (
                len(z.infolist()) > 400
                or sum(f.file_size for f in z.infolist()) > 12000000
            ):
                raise ValueError
            for name in z.namelist():
                if (
                    name.lower().endswith((".bin", ".exe"))
                    or b"<!DOCTYPE" in z.read(name).upper()
                ):
                    raise ValueError
        if ext == "docx":
            from docx import Document

            doc = Document(io.BytesIO(data))
            for i, p in enumerate(doc.paragraphs, 1):
                emit(f"Paragraph {i}", p.text)
            for i, t in enumerate(doc.tables, 1):
                for j, row in enumerate(t.rows, 1):
                    emit(f"Table {i} row {j}", ": ".join(c.text for c in row.cells))
        else:
            from openpyxl import load_workbook

            wb = load_workbook(
                io.BytesIO(data), read_only=True, data_only=True, keep_links=False
            )
            for sheet in wb:
                if (sheet.max_row or 0) > 600 or (sheet.max_column or 0) > 50:
                    raise ValueError
                for i, row in enumerate(sheet.values, 1):
                    if i > 600 or len(row) > 50:
                        raise ValueError
                    emit(
                        f"{sheet.title} row {i}",
                        ": ".join(str(x) for x in row if x is not None),
                    )
    elif ext == "wav":
        import wave
        from pathlib import Path

        model = Path(__file__).resolve().parents[1] / ".work" / "whisper"
        with wave.open(io.BytesIO(data)) as f:
            if f.getnframes() / f.getframerate() > 90 or not model.is_dir():
                raise ValueError
            import numpy as np

            if f.getsampwidth() != 2 or f.getnchannels() > 2:
                raise ValueError
            pcm = (
                np.frombuffer(f.readframes(f.getnframes()), dtype="<i2")
                .reshape(-1, f.getnchannels())
                .mean(axis=1)
                / 32768
            )
            audio = np.interp(
                np.arange(0, len(pcm), f.getframerate() / 16000),
                np.arange(len(pcm)),
                pcm,
            ).astype("float32")
        from faster_whisper import WhisperModel

        segments, _ = WhisperModel(
            str(model),
            device="cpu",
            compute_type="int8",
            local_files_only=True,
            cpu_threads=2,
        ).transcribe(audio, language="en")
        for s in segments:
            emit(f"{s.start:.1f}s (ASR)", s.text)
    else:
        text = data.decode("utf-8-sig")
        if re.search(r"[\x00-\x08\x0b\x0e-\x1f]", text) or text.startswith("%PDF"):
            raise ValueError
        if ext == "csv":
            import csv

            for i, row in enumerate(csv.reader(io.StringIO(text)), 1):
                if i > 600:
                    raise ValueError
                emit(f"Row {i}", ": ".join(row))
        else:
            for i, line in enumerate(text.splitlines(), 1):
                emit(f"Line {i}", line)
    if not out:
        raise ValueError
    return out


if __name__ == "__main__":
    if os.name == "posix":
        import resource

        resource.setrlimit(resource.RLIMIT_AS, (1600 * 1024**2,) * 2)
        resource.setrlimit(resource.RLIMIT_CPU, (30, 30))
    print(json.dumps(extract(sys.argv[1], sys.stdin.buffer.read())))
