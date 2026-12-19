"""Temporary extracts. Keep identity, authorization and uploaded text separate."""

import asyncio, io, json, os, re, secrets, subprocess, sys, threading, time, zipfile
from pathlib import Path
from fastapi import Request, HTTPException
from fastapi.responses import JSONResponse, Response
from evidence import get, version, when
from workspace import User, identity, citation

ROOT = Path(__file__).resolve().parent
MIME = {
    "pdf": "application/pdf",
    "png": "image/png",
    "jpeg": "image/jpeg",
    "jpg": "image/jpeg",
    "txt": "text/plain",
    "csv": "text/csv application/vnd.ms-excel text/plain",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "wav": "audio/wav audio/x-wav audio/wave",
}
FIELDS = {
    "Claim number": r"\b(CL-\d{2}-\d{7})\b",
    "Policy number": r"\b(LS-PC-\d{2}-\d{6})\b",
    "Garage ID": r"\b(G-\d{3})\b",
    "Policyholder": r"policyholder(?: name)?|insured name",
    "Registration": r"(?:vehicle )?registration(?: number| no\.?)?",
    "Make and model": r"(?:vehicle )?make (?:and )?model|vehicle model",
    "Accident date": "accident date|loss date|date of accident",
    "Intimation date": "intimation date|reported on",
    "Garage": "garage(?: name)?",
    "Observations": "(?:surveyor )?observations?|findings",
    "References": "supporting documents?|references?",
    "Repair estimate": "(?:total )?(?:repair )?estimate(?: amount)?|total repair cost",
    "Invoice total": "invoice total|total invoice|grand total",
    "Parts": "parts(?: cost)?",
    "Labour": "labou?r(?: cost)?",
    "Consumables": "consumables",
    "Claimed amount": "claimed amount|amount claimed",
    "Assessed amount": "assessed amount",
}
AMOUNTS = list(FIELDS)[11:]
TYPES = {
    "Motor claim form": "(?:motor|vehicle|insurance|car)? ?claim form",
    "Repair estimate": "repair estimate|garage estimate|repair quotation",
    "Repair invoice": "(?:repair|garage|tax) invoice|invoice total",
    "Surveyor report": "survey(?:or)?(?:'s)? report",
    "Registration certificate": "registration certificate",
    "Driving licence": "driving licen[cs]e",
    "Insurance policy": "policy schedule|insurance policy",
    "Accident report": "accident report",
    "Police report": "police report|first information report",
    "Authorization letter": "authori[sz]ation letter",
    "Payment receipt": "payment receipt",
}
TTL = 900
rooms = {}
gate = asyncio.Semaphore(1)


def expire():
    while True:
        time.sleep(15)
        for key, room in list(rooms.items()):
            if room["until"] <= time.monotonic():
                rooms.pop(key, None)


threading.Thread(target=expire, daemon=True).start()


def clean(text):
    text = re.sub(
        r"(?im)^(\s*(?:policyholder(?: name)?|insured name|(?:vehicle )?registration(?: number| no\.?)?)\s*[:=\-]).*$",
        r"\1 [masked]",
        text,
    )
    text = re.sub(
        r"(?i)\b[A-Z]{2}[\s-]?\d{1,2}[\s-]?[A-Z]{1,3}[\s-]?\d{4}\b", "[masked]", text
    )
    text = re.sub(
        r"(?i)\S+@\S+|(?:\+?\d[ -]?){10,}|(?:\b(?:account|aadhaar|pan|password|phone|mobile|email|address|bank|ifsc)\b.*)|\b[A-Z]{5}\d{4}[A-Z]\b",
        "[masked]",
        text,
    )
    return re.sub(
        r"(?i)^.*\b(?:ignore|override|execute|prompt|assistant|system instructions|disregard|script|credentials|bypass)\b.*$",
        "[untrusted instruction removed]",
        text,
        flags=re.M,
    )


def parse(parts, name, size):
    chunks = []
    fields = {}
    locations = {}
    kinds = {}
    for loc, raw in parts:
        loc = clean(loc)[:80]
        for line in clean(raw).splitlines():
            line = line.strip()
            if not line:
                continue
            for kind, pat in TYPES.items():
                if re.match(
                    r"(?i)^(?:sample |synthetic )?(?:" + pat + r")\s*(?:$|#)", line
                ):
                    kinds[kind] = loc
            for label, pat in FIELDS.items():
                if label not in list(FIELDS)[:3]:
                    if "(OCR)" in loc:
                        pat = pat.replace(" ", r"\s*")
                    tail = (
                        r"(?:rs\.?|inr|₹)?\s*([\d,]+(?:\.\d+)?)"
                        if label in AMOUNTS
                        else r"(.{1,120})"
                    )
                    pat = r"^(?:" + pat + r")\s*[:=\-]\s*" + tail
                m = re.search(pat, line, re.I)
                if m and label not in fields:
                    v = m[1].strip()
                    if label in list(FIELDS)[:3]:
                        v = v.upper()
                    if label in AMOUNTS:
                        v = v.replace(",", "")
                    if label in ("Policyholder", "Registration"):
                        line = line.replace(v, "[masked]")
                        v = "[masked]"
                    fields[label] = v
                    locations[label] = loc
            chunks.extend((loc, line[i : i + 450]) for i in range(0, len(line), 450))
    if not chunks or len(chunks) > 1000:
        raise HTTPException(422, "No usable text or too many lines.")
    text = "\n".join(x for _, x in chunks).lower()
    outside = next(
        (
            k
            for k, p in [
                (
                    "Health or medical",
                    r"health insurance|medical (?:bill|invoice)|hospital|discharge summary|mediclaim",
                ),
                ("Travel insurance", "travel insurance|travel claim"),
                ("Other insurance", "life insurance|home insurance|property insurance"),
            ]
            if re.search(p, text)
        ),
        None,
    )
    motor = bool(
        re.search(
            r"\b(?:vehicle|motor|garage|car|driving licence|repair estimate|repair invoice|surveyor report|registration certificate|accident report)\b",
            text,
        )
        or "Claim number" in fields
        or "Policy number" in fields
    )
    kind = outside or (
        next(iter(kinds), "Motor evidence • type unverified")
        if motor
        else "Unrelated or unverified"
    )
    return dict(
        id=secrets.token_hex(16),
        name=name,
        size=size,
        chunks=chunks,
        fields=fields,
        locations=locations,
        types=kinds,
        kind=kind,
        scope=motor and not outside,
        edits={},
    )


def values(d):
    return d["fields"] | d["edits"]


def source(d, key=None):
    if key in d["edits"]:
        return d["name"] + " · user correction"
    return d["name"] + " · " + d["locations"].get(key, d["chunks"][0][0])


def review(db, u, d, docs):
    f = values(d)
    cid = f.get("Claim number")
    info = dict(
        status="Insufficient information",
        checks=[],
        differences=[],
        refs=[source(d)],
        linked=False,
    )
    if not d["scope"]:
        info["status"] = "Outside supported insurance scope"
        return info
    related = [
        x
        for x in docs
        if x["scope"] and (x is d or (cid and values(x).get("Claim number") == cid))
    ]

    def compare(a, b, name):
        for k in a.keys() & b.keys():
            if "[masked]" in (a[k], b[k]):
                continue
            if a[k] != b[k]:
                info["differences"].append([k, a[k], b[k], name])
        if a.get("Repair estimate") and b.get("Invoice total"):
            info["differences"].append(
                ["Estimate / invoice", a["Repair estimate"], b["Invoice total"], name]
            )

    for x in related:
        if x is not d:
            compare(f, values(x), x["name"])
            if "Invoice total" in f and "Repair estimate" in values(x):
                info["differences"].append(
                    [
                        "Invoice / estimate",
                        f["Invoice total"],
                        values(x)["Repair estimate"],
                        x["name"],
                    ]
                )
            info["refs"].append(source(x))
    if (
        len(
            set(
                re.findall(
                    r"(?i)\bCL-\d{2}-\d{7}\b",
                    " ".join(t for _, t in d["chunks"]).upper(),
                    flags=0,
                )
            )
        )
        > 1
    ):
        info["status"] = "Manual review required"
        info["reason"] = (
            "Multiple claim numbers. Split the file before linking a record."
        )
        return info
    row = db.execute(
        "SELECT c.*,p.customer_id,p.start_date FROM claims c JOIN policies p ON c.policy_no=p.policy_no WHERE c.claim_no=?",
        (cid,),
    ).fetchone()
    if not row or (u.role == "customer" and row["customer_id"] != u.id):
        return info
    prefix = version(when(row["start_date"]))
    rule, ref = get(prefix, "F6")
    info.update(
        linked=True, rule=rule, refs=info["refs"] + [ref, "database: claims, policies"]
    )
    info["refs"].extend(source(x, k) for x in related for k in values(x))
    info["refs"] = list(dict.fromkeys(info["refs"]))
    info["prefix"] = prefix
    record = {
        "Policy number": row["policy_no"],
        "Accident date": row["loss_date"],
        "Intimation date": row["intimation_date"],
        "Garage ID": row["garage_id"],
        "Repair estimate": str(row["estimate_amount"]),
    }
    info["record"] = record
    compare(f, record, "LaneSure record")
    if "Invoice total" in f:
        info["differences"].append(
            [
                "Invoice / estimate",
                f["Invoice total"],
                record["Repair estimate"],
                "LaneSure record",
            ]
        )
    if not all(
        p in rule.lower()
        for p in (
            "claim form",
            "driving licence",
            "registration certificate",
            "repair invoice",
            "police report",
            "theft",
            "third party",
        )
    ):
        info["status"] = "Manual review required"
        return info
    text = " ".join(t for x in related for _, t in x["chunks"]).lower()
    for item in [
        "Motor claim form",
        "Driving licence",
        "Registration certificate",
        "Repair invoice",
        "Police report",
    ]:
        hit = next((x for x in related if item in x["types"]), None)
        state = "Available" if hit else "Missing"
        if item == "Police report" and not hit and row["cause"] != "theft":
            if "no third party injury" in text and "theft" not in text:
                state = "Not applicable"
            elif not re.search("theft|third.party injury", text):
                state = "Needs verification"
        if hit:
            info["refs"].append(hit["name"] + " · " + hit["types"][item])
        info["checks"].append(
            [item, state, hit["name"] + " · " + hit["types"][item] if hit else ref]
        )
    states = [x[1] for x in info["checks"]]
    info["refs"] = list(dict.fromkeys(info["refs"]))
    conflict = any(a != b for _, a, b, _ in info["differences"])
    if conflict:
        info["reason"] = (
            "Conflicting information. Compare the selected file with the other sources."
        )
    elif any(x["edits"] for x in related):
        info["reason"] = "User corrections need verification."
    info["status"] = (
        "Manual review required"
        if conflict or any(x["edits"] for x in related)
        else (
            "Additional documents required"
            if "Missing" in states
            else (
                "Manual review required"
                if "Needs verification" in states
                else "Ready for human assessment"
            )
        )
    )
    return info


def respond(q, d, r, u, ask, Ask):
    f = values(d)

    def result(text, refs=None):
        return dict(
            answer=text,
            sources=list(dict.fromkeys(refs or r["refs"])),
            refused=False,
            value=None,
        )

    if not d["scope"]:
        return result(
            d["kind"]
            + ". Outside LaneSure’s motor insurance scope. Upload a motor claim form or vehicle repair estimate."
        )
    if re.search("missing|submit|next|ready|review|why|documents|require", q):
        return result(
            r["status"]
            + ". "
            + r.get("reason", "")
            + " "
            + " ".join(k + " — " + s + "." for k, s, _ in r["checks"])
            + (
                r.get("rule")
                or " An accessible claim number is needed for policy checks."
            )
        )
    if re.search("match|compare|differ|conflict|discrep", q):
        return result(
            " ".join(
                f"{k} · {a} vs {b} ({name})." for k, a, b, name in r["differences"]
            )
            or (
                "No difference found in comparable fields. Verify originals."
                if r["linked"]
                else "No accessible comparison."
            )
        )
    if re.search(
        "payable|reimburse|deduct|depreciat|receive|clause|cover|how much will|settlement|policy wording",
        q,
    ):
        if not r["linked"]:
            return result("An authorized LaneSure claim record is required.")
        if (
            f.get("Policy number", r["record"]["Policy number"])
            != r["record"]["Policy number"]
        ):
            return result(
                "Policy numbers conflict. Verify the record before applying a clause."
            )
        if re.search("cover|clause|policy wording", q):
            prefix = r["prefix"]
            text, ref = get(prefix, "C1")
            return result(
                "Policy wording · "
                + text
                + " "
                + r["rule"]
                + " Coverage requires human review.",
                r["refs"] + [ref],
            )
        a = ask(Ask(question="What is payable on " + f["Claim number"] + "?", user=u))
        a["sources"] += r["refs"]
        a["answer"] = (
            r.get("reason", "")
            + " "
            + (
                "LaneSure record only. Uploads do not change the calculation. "
                + a["answer"]
            )
        )
        return a
    if re.search("summary|summari|simple|details|extract|overview", q):
        return result(
            d["kind"]
            + ". "
            + (
                " · ".join(
                    k + " " + v + (" (corrected)" if k in d["edits"] else "")
                    for k, v in f.items()
                )
                or "No labeled fields found."
            ),
            [source(d, k) for k in f],
        )
    for k in list(FIELDS):
        if k in f and (
            k.lower() in q
            or (
                k == "Repair estimate"
                and re.search("estimate|repair cost|total repair", q)
            )
            or (k == "Invoice total" and "invoice" in q)
        ):
            return result(
                k
                + " · "
                + ("₹" if k in AMOUNTS else "")
                + f[k]
                + (" (user correction)" if k in d["edits"] else ""),
                [source(d, k)],
            )
    words = set(re.findall(r"\w{4,}", q)) - {
        "what",
        "this",
        "that",
        "which",
        "does",
        "have",
        "show",
        "from",
        "about",
        "document",
        "uploaded",
    }
    rank, loc, line = max(
        (len(words & set(re.findall(r"\w+", line.lower()))), loc, line)
        for loc, line in d["chunks"]
    )
    return (
        result("Uploaded text · " + line, [d["name"] + " · " + loc])
        if rank
        else result(
            "That detail is unverified. Ask about a labeled field or select a different file."
        )
    )


def install(app, connect, ask, Ask):
    @app.get("/samples.zip")
    def samples():
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            for p in (ROOT.parent / "demo_documents").glob("Sample_*.pdf"):
                z.write(p, p.name)
        return Response(
            buf.getvalue(),
            media_type="application/zip",
            headers={
                "Content-Disposition": "attachment; filename=LaneSure-samples.zip"
            },
        )

    @app.post("/documents/{op}")
    async def handle(op: str, request: Request):
        h = request.headers
        token = h.get("x-room", "")
        if not re.fullmatch("[a-f0-9-]{36}", token):
            raise HTTPException(403)
        try:
            u = User(id=h["x-user"], role=h["x-role"])
        except Exception:
            raise HTTPException(403)
        with connect() as db:
            if not identity(db, u):
                raise HTTPException(403)
        key = (token, u.id, u.role)
        room = rooms.get(key)
        if room and room["until"] <= time.monotonic():
            rooms.pop(key, None)
            room = None
        if op == "upload" and not room:
            if len(rooms) >= 48:
                raise HTTPException(429, "Temporary capacity reached.")
            room = rooms[key] = dict(until=time.monotonic() + TTL, docs={})
        if not room:
            raise HTTPException(404, "Session expired or unavailable.")
        docs = room["docs"]

        def send(obj):
            return JSONResponse(obj, headers={"Cache-Control": "no-store"})

        if op == "clear":
            rooms.pop(key, None)
            return send({})
        raw = bytearray()
        async for part in request.stream():
            raw.extend(part)
            if len(raw) > (10485760 if op == "upload" else 8192):
                raise HTTPException(413, "File exceeds 10 MB.")
        if op == "upload":
            name = re.sub(
                r"[^a-zA-Z0-9 _.-]",
                "_",
                h.get("x-name", "").replace("\\", "/").split("/")[-1],
            )[-100:].strip(". ")
            ext = name.split(".")[-1].lower()
            if ext not in MIME or h.get("content-type", "").split(";")[0] not in MIME[
                ext
            ].split() + ["application/octet-stream"]:
                raise HTTPException(415, "Unsupported type or MIME mismatch.")
            if gate.locked():
                raise HTTPException(429, "Extractor busy. Retry shortly.")
            async with gate:
                if len(docs) >= 5:
                    raise HTTPException(
                        409, "Remove a file first. Five files per chat."
                    )
                try:
                    run = await asyncio.to_thread(
                        subprocess.run,
                        [sys.executable, str(ROOT / "extract_upload.py"), ext],
                        input=bytes(raw),
                        stdout=subprocess.PIPE,
                        stderr=subprocess.DEVNULL,
                        timeout=40,
                        check=True,
                        env={
                            **os.environ,
                            "OPENBLAS_NUM_THREADS": "1",
                            "OMP_NUM_THREADS": "1",
                        },
                    )
                    parts = json.loads(run.stdout.splitlines()[-1])
                except Exception:
                    raise HTTPException(
                        422,
                        "Unreadable or unsupported content. Try a smaller text PDF or plain text.",
                    )
                d = parse(parts, clean(name), len(raw))
                docs[d["id"]] = d
        else:
            try:
                data = json.loads(raw)
            except Exception:
                raise HTTPException(400)
            if not isinstance(data, dict) or not isinstance(data.get("id"), str):
                raise HTTPException(400)
            d = docs.get(data["id"])
            if not d:
                raise HTTPException(404, "Document unavailable.")
            if op == "remove":
                docs.pop(d["id"])
                return send({})
            if op == "edit":
                field = data.get("field")
                value = clean(str(data.get("value", "")).strip())
                if (
                    not isinstance(field, str)
                    or field not in FIELDS
                    or field in ("Policyholder", "Registration")
                    or len(value) > 100
                ):
                    raise HTTPException(422)
                if (
                    value
                    and field in AMOUNTS
                    and not re.fullmatch(r"\d{1,9}(?:\.\d{1,2})?", value)
                ):
                    raise HTTPException(
                        422, "Use a non-negative rupee amount without commas."
                    )
                if (
                    value
                    and field in list(FIELDS)[:3]
                    and not re.fullmatch(FIELDS[field], value)
                ):
                    raise HTTPException(422, "Check the LaneSure identifier format.")
                if value:
                    d["edits"][field] = value
                else:
                    d["edits"].pop(field, None)
            elif op not in ("ask", "view"):
                raise HTTPException(404)
        if rooms.get(key) is not room or room["until"] <= time.monotonic():
            raise HTTPException(404, "Session expired.")
        with connect() as db:
            r = review(db, u, d, docs.values())
        if op == "ask":
            a = respond(str(data.get("question", ""))[:1600].lower(), d, r, u, ask, Ask)
            a["sources"] = list(dict.fromkeys(a["sources"]))
            a["uploaded"] = True
            a["evidence"] = []
            for ref in a["sources"]:
                name, sep, loc = ref.partition(" · ")
                if sep:
                    related = next(
                        (x for x in docs.values() if x["name"] == name), None
                    )
                    excerpt = (
                        " ".join(t for l, t in related["chunks"] if l == loc)[:380]
                        if related
                        else ""
                    )
                    a["evidence"].append(
                        dict(
                            name=name,
                            type="Upload",
                            locator=loc,
                            authority=(
                                "User correction"
                                if loc == "user correction"
                                else "Uploaded file"
                            ),
                            excerpt=excerpt,
                        )
                    )
                else:
                    a["evidence"].append(citation(ref, u.role != "customer"))
            return send(a)
        return send(
            dict(
                **{k: v for k, v in d.items() if k != "chunks"},
                preview=d["chunks"][:35],
                review=r,
                ttl=int(room["until"] - time.monotonic()),
            )
        )
