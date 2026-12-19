"""Allowlisted projections for the desk. No file-serving or free-form SQL."""

import re
from fastapi import HTTPException
from pydantic import BaseModel, Field
from evidence import TODAY, chunks, meta, version, get, when, page_numbers
from rules import payout, authority


class User(BaseModel):
    role: str
    id: str = Field(max_length=60)


class Browse(BaseModel):
    deductible: int | None = Field(None, ge=0, le=10000000)
    user: User
    query: str = Field("", max_length=100)
    category: str = Field("", max_length=30)
    page: int = Field(0, ge=0, le=10000)
    claim: str = Field("", max_length=20)


def identity(db, u):
    if u.role == "customer":
        return db.execute(
            "SELECT full_name,phone FROM customers WHERE customer_id=?", (u.id,)
        ).fetchone()
    if u.role in ("claims_manager", "claims_executive"):
        return db.execute(
            "SELECT staff_id FROM staff WHERE staff_id=? AND role=?", (u.id, u.role)
        ).fetchone()


PUBLIC = {"01": "v4", "02": "v3", "15": "v5", "03": "Add-ons", "14": "Grievances"}
STAFF = ("04_", "16_", "05_", "Circular_", "Memo_", "bulletin_", "26_", "07_")
MEDIA = ("chat_", "helpline_recording", "SV-")


def clean(text):
    if re.search(
        r"(?i)@|(?:\d[ -]?){10}|(?:CL|LS-PC|CU)-\d|password|assistant|ignore|instruction|prompt|<|https?://|fraud|aadhaar|SIU\b",
        text,
    ):
        return ""
    return text.split(" Part ")[0][:700]


def citation(ref, staff, case=None):
    if ref.startswith("database:"):
        return {
            "name": "Claims database",
            "locator": ref.split(": ", 1)[1],
            "type": "Database",
        }
    name, _, loc = ref.partition(", ")
    info = {
        "name": name,
        "locator": loc,
        "type": (
            "Database"
            if ref.startswith("database")
            else name.rsplit(".", 1)[-1].upper()
        ),
    }
    if ref in page_numbers:
        info["page"] = page_numbers[ref]
    if ref not in chunks:
        return info
    m = meta[ref]
    is_contract = name[:2] in PUBLIC
    scoped_media = case and name.startswith(MEDIA) and m["claim"] == case
    if not (
        is_contract
        or name.startswith("20_")
        or (staff and name.startswith(STAFF))
        or scoped_media
    ):
        return info
    body = chunks[ref]
    if scoped_media:
        body = body.replace(case, "").strip()
    excerpt = clean(body)
    if excerpt:
        info["excerpt"] = excerpt
    if name[:2] in ("01", "02", "15"):
        v = name[:2]
        info.update(
            version=PUBLIC[v],
            authority="Policy wording",
            status="Current" if v == version(TODAY) else "Earlier wording",
        )
        d = when(get(v, "A1")[0], None)
        if d:
            info["effective"] = str(d)
    elif m["start"]:
        info.update(effective=str(m["start"]), status=m["status"])
        if m["end"]:
            info["until"] = str(m["end"])
    if name.startswith("Circular"):
        info["authority"] = "Claims circular"
    elif name.startswith("16_"):
        info["authority"] = "Claims manual"
    elif name.startswith("04_"):
        info["authority"] = "Issued SOP"
    elif is_contract and not info.get("version"):
        info["authority"] = PUBLIC[name[:2]]
    return info


def attach(ans, u):
    if ans["refused"]:
        return ans
    case = ans.get("claim", {}).get("number")
    from authority import differences

    ans["conflicts"] = differences(ans["sources"])
    if case and ans.get("value") == ans["claim"]["status"]:
        rule, src = get("04", "section 9")
        stage = re.search(r"\b" + re.escape(ans["value"]) + r": ([^.]+)", rule)
        if stage:
            ans["stage"] = clean(stage[1])
            ans["sources"].append(src)
    ans["evidence"] = [citation(r, u.role != "customer", case) for r in ans["sources"]]
    return ans


def library(req):
    rows = []
    for r, t in chunks.items():
        cat = PUBLIC.get(r[:2])
        if not cat or (req.category and cat != req.category):
            continue
        if not clean(t) or req.query.lower() not in (r + " " + t).lower():
            continue
        rows.append(dict(citation(r, False), category=cat))
    return {"rows": rows[req.page * 8 : req.page * 8 + 8], "total": len(rows)}


def clause(q):
    match = re.fullmatch(
        r"explain (v[345]|add-ons|grievances) (schedule [abc]|[a-z]\d+a?)\??", q
    )
    if not match:
        return
    prefix = next(k for k, v in PUBLIC.items() if v.lower() == match[1])
    loc = match[2].title() if "schedule" in match[2] else match[2].upper()
    text, ref = get(prefix, loc)
    if clean(text):
        return dict(answer=clean(text), sources=[ref], value=None, refused=False)


def claims(db, req, simulate=False):
    owner = req.user.id if req.user.role == "customer" else None
    where = """ FROM claims c JOIN policies p USING(policy_no)
      WHERE (? IS NULL OR p.customer_id=?) AND instr(c.claim_no,?)>0 AND (?='' OR c.status=?) AND (?='' OR c.claim_no=?)"""
    params = (
        owner,
        owner,
        req.query.upper().strip(),
        req.category,
        req.category,
        req.claim,
        req.claim,
    )
    rows = db.execute(
        """SELECT c.claim_no,c.status,c.loss_date,c.cause,c.policy_no,p.start_date,
      p.make,p.model,c.intimation_date,c.loss_city,p.engine_cc,p.voluntary_deductible,p.addons,p.registration_date,p.idv,c.estimate_amount"""
        + where
        + " ORDER BY c.loss_date DESC,c.claim_no LIMIT 8 OFFSET ?",
        (*params, req.page * 8),
    ).fetchall()
    result = {
        "rows": [
            {
                k: r[k]
                for k in (
                    "claim_no",
                    "status",
                    "loss_date",
                    "cause",
                    "policy_no",
                    "make",
                    "model",
                )
            }
            for r in rows
        ],
        "total": db.execute("SELECT count(*)" + where, params).fetchone()[0],
    }
    if req.claim and rows:
        r = rows[0]
        detail = result["rows"][0]
        detail["items"] = [
            dict(x)
            for x in db.execute(
                "SELECT part_name,action,part_cost,labour_cost FROM claim_items WHERE claim_no=?",
                (req.claim,),
            )
        ]
        detail["wording"] = PUBLIC[version(when(r["start_date"]))]
        detail["start"] = r["start_date"]
        try:
            calc = {}
            value, total, _, _ = payout(db, r, calc)
            if simulate:
                hypothetical = dict(r, voluntary_deductible=req.deductible)
                return dict(original=value, hypothetical=payout(db, hypothetical)[0])
            detail["authority"] = authority(r, value, total)[0]
            detail["calculation"] = calc
        except (KeyError, IndexError, TypeError, ValueError, StopIteration):
            detail["unavailable"] = True
    return result
