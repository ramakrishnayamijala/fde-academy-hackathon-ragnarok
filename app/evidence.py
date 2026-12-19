"""Clause index, reviewed media, register and time-aware lookup."""

import hashlib, json, math, os, re
from collections import Counter
from datetime import date, datetime
from pathlib import Path
import numpy as np
import docx
from zipfile import ZipFile
from xml.etree import ElementTree as ET
import openpyxl
import pymupdf as pdf

HERE = Path(__file__).resolve().parent
DATA = Path(os.getenv("DATA_DIR", HERE.parent / "data")).resolve()
ROOT = DATA / "documents"
TODAY = date(2026, 12, 18)
FILES = {
    p.name: p
    for p in ROOT.rglob("*")
    if p.is_file() and not {"_archive", "21_Other_Insurers"}.intersection(p.parts)
}
chunks = {}
events = {}
media = {}
warnings = []
review = {}
proposals = {}


def read_csv(p):
    for encoding in ("utf-8-sig", "cp1252", "latin1"):
        try:
            return p.read_text(encoding=encoding)
        except UnicodeDecodeError:
            continue


def path(prefix):
    return next(p for n, p in FILES.items() if n.startswith(prefix))


page_numbers = {}


def add(p, loc, body):
    ref = f"{p.name}, {loc}"
    chunks[ref] = " ".join(body.split())
    return ref


def get(prefix, loc):
    ref = f"{path(prefix).name}, {loc}"
    return chunks[ref], ref


def when(text, default=TODAY):
    for fmt, pattern in [
        ("%Y-%m-%d", r"\d{4}-\d\d-\d\d"),
        ("%d %B %Y", r"\d{1,2} [A-Za-z]+ \d{4}"),
        ("%d %b %Y", r"\d{1,2} [A-Za-z]+ \d{4}"),
        ("%B %Y", r"\b[A-Za-z]+ \d{4}\b"),
    ]:
        for m in re.findall(pattern, text):
            try:
                return datetime.strptime(m, fmt).date()
            except ValueError:
                pass
    return default


for row in json.loads((HERE / "reviewed.json").read_text(encoding="utf8")):
    p = FILES.get(row["file"])
    if not p or hashlib.sha256(p.read_bytes()).hexdigest() != row["sha256"]:
        warnings.append(row["file"])
        continue
    ref = add(p, row["locator"], row["text"])
    match = re.search(r"CL-\d+-\d+", row["text"])
    media[
        (
            p.name.split("-")[-1][:2]
            if p.name.startswith("Circular")
            else (p.parent.name[:2] if match else p.name[:2])
        ),
        match[0] if match else "",
    ] = (row["text"], ref)

for p in sorted(FILES.values()):
    prefix = p.name[:2]
    try:
        if prefix in ("01", "02", "03", "14", "15", "16") and p.suffix == ".pdf":
            with pdf.open(p) as f:
                raw = "\n\f\n".join(
                    page.get_text().split("LaneSure General Insurance Limited")[0]
                    for page in f
                )
            raw = raw.replace("E-\n", "E-")
            pat = (
                r"(?m)^(\d+\.\d+|E-\d\d)\n"
                if prefix == "16"
                else r"(?m)^([A-Z]\d+A?)\n|^(Schedule [ABC]):"
            )
            marks = list(re.finditer(pat, raw))
            for i, m in enumerate(marks):
                loc = m[0].strip(":\n")
                if (
                    prefix == "16"
                    and raw[: m.start()].rfind("Annexure C: Register of endorsements")
                    > len(raw) * 0.6
                ):
                    if not loc.startswith("E-"):
                        continue
                    end = raw.find("\nE-", m.end())
                    loc = "Annexure C " + loc
                else:
                    end = marks[i + 1].start() if i + 1 < len(marks) else len(raw)
                ref = add(p, loc, raw[m.end() : end])
                page_numbers[ref] = 1 + raw.count("\f", 0, m.start())
        elif p.name.startswith("Circular") and "scanned" not in p.name:
            with pdf.open(p) as f:
                add(p, "page 1", f[0].get_text())
        elif prefix == "05" or p.name.startswith("Memo_"):
            with pdf.open(p) as f:
                add(p, "page 1", f[0].get_text())
        elif prefix == "25":
            # Proposals stay outside the issued SOP index.
            with ZipFile(p) as z:
                root = ET.fromstring(z.read("word/document.xml"))
                for tag in ("ins", "del"):
                    proposals[tag] = [
                        "".join(e.itertext()) for e in root.findall(".//{*}" + tag)
                    ]
        elif prefix in ("22", "fa") and p.suffix == ".pdf":
            try:
                with pdf.open(p) as f:
                    review[p.name] = "requires review" if f.page_count else "damaged"
            except Exception:
                review[p.name] = "damaged"
        elif prefix == "04":
            raw = "\n".join(x.text for x in docx.Document(p).paragraphs)
            for n, body in re.findall(r"(?ms)^(\d+)\. (.*?)(?=^\d+\. |\Z)", raw):
                add(p, "section " + n, body)
        elif p.name.startswith("bulletin"):
            for i, line in enumerate(p.read_text(encoding="utf8").splitlines(), 1):
                g = re.search(r"garage (G-\d+)", line, re.I)
                if g and "cashless" in line:
                    series = events.setdefault(g[1], [])
                    if "Correction" in line and series:
                        chunks.pop(series.pop()[2], None)
                    series.append(
                        (
                            when(line),
                            "no" if "suspended" in line else "yes",
                            add(p, "line " + str(i), line),
                        )
                    )
    except Exception as exc:
        warnings.append(p.name + " " + type(exc).__name__)

rates = {}


def load_tables():
    network = openpyxl.load_workbook(path("07"))["Network"]
    for i, row in enumerate(network.values, 1):
        if i > 2 and str(row[0]).startswith("G-"):
            events.setdefault(row[0], []).append(
                (
                    date(2026, 11, 1),
                    row[3].lower(),
                    add(path("07"), f"Network row {i}", " ".join(map(str, row))),
                )
            )
    labour = openpyxl.load_workbook(path("26"))

    for i, row in enumerate(labour["Rates_2026"].values, 1):
        if i > 1 and type(row[2]) == int:
            for tier in range(1, 4):
                formula = row[2 + tier]
                if formula != f"=ROUND(C{i}*Multipliers!$B${tier+1},0)":
                    continue
                factor = labour["Multipliers"][f"B{tier+1}"].value
                value = int(row[2] * factor + 0.5)
                ref = add(
                    path("26"),
                    f"Rates_2026 {chr(67+tier)}{i} and Multipliers B{tier+1}",
                    f"{row[0]} {row[1]} labour tier {tier} ₹{row[2]} × {factor} = ₹{value}",
                )
                rates[row[0].lower(), tier] = (value, ref)


try:
    load_tables()
except Exception as exc:
    warnings.append("Workbook " + type(exc).__name__)


def version(day):
    return max(
        (when(get(p, "A1")[0], date.min), p)
        for p in ("01", "02", "15")
        if when(get(p, "A1")[0], date.min) <= day
    )[1]


def tokens(text):
    return [
        w.rstrip("s")
        for w in re.findall(r"[a-z0-9]+(?:-\d+)*", text.lower())
        if w
        not in "the that what how can do a to of and on for is in an my from are it at by".split()
    ]


index = {r: Counter(tokens(t)) for r, t in chunks.items()}
df = Counter(w for bag in index.values() for w in bag)
avg = sum(map(lambda b: sum(b.values()), index.values())) / len(index)
aliases = {
    "rc": "registration certificate digilocker",
    "flatbed": "towing",
    "hauled": "towing",
    "spoiler": "fibreglass",
    "notify": "intimate",
    "report": "intimate",
    "mileage": "odometer",
    "windscreen": "windshield",
    "paint": "painting",
    "delay": "complaint",
    "deadline": "within",
    "waiver": "relief",
    "night": "night-time",
    "tyre": "tyres",
    "frequency": "update",
    "tow": "towing",
    "bonus": "ncb",
    "contact": "phone",
}


def metadata(ref, body):
    loc = ref.split(", ", 1)[1]
    status = "issued"
    start = end = None
    if "Annexure C E-" in loc:
        status = (
            "proposed"
            if "Proposed" in body
            else "approved" if "Approved" in body else "withdrawn"
        )
        start = when(body)
        if status == "withdrawn":
            end = when(body.split("Withdrawn")[-1])
    elif ref.startswith("20_"):
        start = when(body)
    elif ref.startswith("Circular"):
        start = when(
            body.split("effect from")[-1] if "With effect from" in body else body
        )
        if "-33_scanned" in ref:
            end = when(
                get("Circular_LS-CL-2026-36", "page 1")[0].split("effect from")[-1]
            )
        elif "-41_scanned" in ref or "-44_scanned" in ref:
            end = when(
                body.split("through")[-1]
                if "through" in body
                else body.split("before")[-1].split(".")[0]
            )
            if "through" in body:
                end = date.fromordinal(end.toordinal() + 1)
    return dict(
        status=status,
        start=start,
        end=end,
        version=ref[:2] if ref.startswith(("01_", "02_", "15_")) else None,
        claim=next(iter(re.findall(r"CL-\d\d-\d{7}", body)), None),
        authority=2 if ref.startswith(("01_", "02_", "15_", "03_", "14_")) else 1,
        region=(
            "West-3"
            if "Kolhapur and Satara" in body
            else "North-2" if "North-2" in body else None
        ),
    )


meta = {r: metadata(r, t) for r, t in chunks.items()}


def active(r, day):
    m = meta[r]
    return (
        m["status"] != "proposed"
        and (not m["start"] or m["start"] <= day)
        and (not m["end"] or day < m["end"])
    )


# Latent semantic indexing on the issued corpus. Project queries into the same
# low-rank TF-IDF space. Dense similarity can rerank, never authorize a record.
vocab = {w: i for i, w in enumerate(df)}
idf = np.array([math.log((len(index) + 1) / (df[t] + 0.5)) for t in vocab], dtype="f")


def vector(bag):
    v = np.zeros(len(vocab), dtype="f")
    for t, n in bag.items():
        if t in vocab:
            v[vocab[t]] = 1 + math.log(n)
    v *= idf
    return v / max(np.linalg.norm(v), 1e-8)


matrix = np.stack([vector(b) for b in index.values()])
_, basis = np.linalg.eigh(matrix @ matrix.T)
projection = matrix.T @ basis[:, -64:]
projection /= np.maximum(np.linalg.norm(projection, axis=0), 1e-6)
latent = matrix @ projection
latent /= np.maximum(np.linalg.norm(latent, axis=1, keepdims=True), 1e-6)
aliases.update(
    {
        "flatbed": "towing reimburse",
        "tow": "towing reimburse",
        "hauled": "towing reimburse",
        "haul": "towing",
        "notify": "intimate loss",
        "waterlogging": "flood",
        "accident": "collision",
        "zero": "nil",
        "reporting": "intimate",
        "payout": "payable",
        "buk": "certificate",
        "windscreen": "windshield",
        "escalation": "grievance",
        "intimation": "intimate",
    }
)


lengths = {r: sum(b.values()) for r, b in index.items()}
aliases.update(
    {"buy": "bought years old", "inform": "intimate", "katega": "depreciation"}
)


def search(q, enhanced=True, scope=None, day=None):
    terms = tokens(q)
    if enhanced:
        terms += tokens(" ".join(aliases.get(t, "") for t in terms))
        concepts = [
            (r"notifi|notify|reporting window", "intimate loss insured helpline"),
            (r"coolant|engine oil|fastener", "consumables payable consumables"),
            (r"write[ -]?off", "constructive total loss salvage idv"),
            (r"complaint|grievance", "grievance"),
            (r"resolv|resolution", "resolves within"),
            (r"disagree|prevail|wins|precedence", "governing wording prevails"),
            (
                r"authori[sz]ing|delegate|letter of authority",
                "written authorisation signed policyholder",
            ),
            (r"assign(ed|ment)?", "assignment"),
        ]
        for pattern, expansion in concepts:
            if re.search(pattern, q, re.I):
                terms += tokens(expansion)
    day = day or when(q)
    v = version(day)
    explicit = re.search(r"\b(?:version\s*|v)(\d+)\b", q, re.I)
    if enhanced and explicit:
        v = next(
            (
                p
                for p in ("01", "02", "15")
                if path(p).stem.endswith("_v" + explicit[1])
            ),
            None,
        )
    if enhanced:
        projected = vector(Counter(terms)) @ projection
        sims = latent @ (projected / max(np.linalg.norm(projected), 1e-6))
    scores = {}
    for i, (r, b) in enumerate(index.items()):
        if scope and not r.startswith(scope):
            continue
        if enhanced and meta[r]["version"] and meta[r]["version"] != v:
            continue
        norm = 0.25 + 0.75 * lengths[r] / avg
        score = sum(
            math.log((len(index) + 1) / (df[t] + 0.5))
            * b[t]
            * 2.2
            / (b[t] + 1.2 * norm)
            for t in terms
            if b[t]
        )
        if enhanced:
            m = meta[r]
            historical = (
                m["region"] and when(q, None) is None and "today" not in q.lower()
            )
            if (not historical and not active(r, day)) or (
                m["claim"] and m["claim"].lower() not in q.lower()
            ):
                continue
            if score:
                score += 3 * float(sims[i]) + 0.35 * m["authority"]
                if "towing" in terms and "towing" in b and "reimburse" in b:
                    score += 6
                if r.startswith("04_") and "update" in terms and "update" in b:
                    score += 3
                if m["claim"]:
                    score += 6
                if r.startswith("20_") and "depreciation" in terms:
                    score += 5
        if score:
            scores[r] = score
    return sorted(scores, key=scores.get, reverse=True)[:5]
