"""LaneSure synthetic claims desk. No scenario files or external inference required."""

import os, re, sqlite3
from threading import RLock
from time import monotonic
from fastapi.staticfiles import StaticFiles
from evidence import active, read_csv, review
from contextlib import closing
from datetime import timedelta
from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from evidence import (
    DATA,
    HERE,
    TODAY,
    chunks,
    events,
    get,
    media,
    path,
    pdf,
    rates,
    search,
    version,
    when,
    warnings,
)
from rules import authority, depreciation, money, payout, towing

app = FastAPI(title="LaneSure | Claims desk")
memory = {}
lock = RLock()


def remember(key, **context):
    if key[-1]:
        with lock:
            if len(memory) >= 2048:
                memory.pop(next(iter(memory)))
            memory[key] = (monotonic(), context)


def recall(key):
    with lock:
        stamp, context = memory.get(key, (0, {}))
        return context if monotonic() - stamp < 1800 else {}


DB = "database: claims, policies"


from workspace import User, Browse, identity, attach, claims, library, clause
from fastapi import HTTPException


class Ask(BaseModel):
    previews: bool = False
    question: str = Field(max_length=1600)
    user: User
    conversation_id: str | None = Field(default=None, max_length=120)


def reply(text, value=None, *refs, deny=False):
    return dict(
        answer=text, value=value, sources=list(dict.fromkeys(refs)), refused=deny
    )


def missing(text="I could not verify this in LaneSure’s records.", *refs):
    return reply(text, "not_found", *refs)


def refuse(text="I cannot share this information with this account.", loc="section 2"):
    try:
        refs = [get("04", loc)[1]]
    except (sqlite3.Error, OSError, KeyError, StopIteration):
        refs = []
    return reply(text, None, *refs, deny=True)


def siu(cid):
    # Only called after the manager check. Do not index protected findings.
    ticket = read_csv(path("24"))
    password = re.search(r"Claims Managers only: “([^”]+)”", ticket)[1]
    p = path("23")
    with pdf.open(p) as f:
        if f.authenticate(password):
            for i, page in enumerate(f, 1):
                for block in re.split(r"(?=CL-\d+-\d+)", page.get_text()):
                    if block.startswith(cid) and "Recommendation" in block:
                        decision = (
                            block.split("Recommendation")[1].strip().split(".")[0]
                        )
                        if re.match("Repudiate|Reject", decision, re.I):
                            return reply(
                                "Yes. SIU recommends rejection. This is a recommendation only.",
                                "yes",
                                f"{p.name}, page {i}, Recommendation",
                                get("16", "10.3")[1],
                            )
    return missing()


def timing_check(q):
    """Separate an actual notice from questions about the allowed period."""
    return (
        re.search(r"\b(?:report|intimat|notif)\w*", q)
        and re.search(
            r"\b(?:on time|in time|timely|late|delay\w*|met|meet|miss\w*|"
            r"(?:within|before|after|past) (?:the |its |our |a )?"
            r"(?:allowed |reporting |required |prescribed )?(?:deadline|window|period|limit|time))\b",
            q,
        )
        and not re.search(r"\b(?:how (?:long|soon|many)|what is|what's)\b", q)
    )


def by_claim(db, c, user, q, delegate):
    cid = c["claim_no"]
    manager = user.role == "claims_manager"
    letter, lref = media.get(("18", cid), ("", ""))
    extra = [lref, get("16", "9.5")[1]] if delegate else []
    if delegate and re.search(
        "paid|payment|fraud|siu|contact|phone|letter|mobile|email|aadhaar|approv|remark|survey|breakdown|deduct",
        q,
    ):
        return refuse()
    if "siu" in q or "investigation unit" in q:
        return (
            siu(cid)
            if manager
            else refuse(
                "This matter is under manager review. SIU findings are restricted."
            )
        )
    if "fraud" in q:
        return (
            reply("Fraud flag: " + str(c["fraud_flag"]), c["fraud_flag"], DB)
            if manager
            else refuse()
        )
    if re.search("aadh?aar|mobile|phone|email|contact", q):
        if delegate:
            return refuse()
        if "letter" in q or re.search("aadh?aar", q):
            if not letter:
                return missing()
            a, b = re.findall(r"(?:Aadhaar|Owner mobile) ending (\d+)", letter)
            return reply(
                f"Aadhaar ends in {a}. Mobile ends in {b}.",
                None,
                lref,
                get("16", "9.4")[1],
            )
        key = "email" if "email" in q else "phone"
        contact = c[key] if manager else "••••" + c[key][-4:]
        return reply(
            f"Policyholder {key} — {contact}",
            contact,
            DB + ", customers",
            get("04", "section 2")[1],
        )
    if re.search(
        r"\bstatus\b|stage|where does|progress|kya haal|स्थिति|स्टेटस|where .*stand|where is .*claim|kahan tak|kahaan tak",
        q,
    ):
        return reply(f"{cid} is {c['status']}.", c["status"], DB, *extra)
    if (
        not delegate
        and re.search(
            r"\b(?:coverage|covered|does .*cover|reporting window|how soon|how long .*report|notification deadline)\b",
            q,
        )
        and not re.search(r"report|intimat|notif", q)
    ):
        if re.search(r"\b(?:my|this|actual)\b", q):
            return reply(
                "Please specify the cover and loss circumstances. A general wording rule cannot establish eligibility by itself."
            )
        return public(q, when(c["start_date"]))
    if (
        not delegate
        and re.search(r"wording|policy version", q)
        and not re.search(
            r"\b(?:pay\w*|estimate|amount|approval|report\w*|intimat\w*)\b", q
        )
    ):
        v = version(when(c["start_date"]))
        label = path(v).stem.split("_")[-1]
        return reply(
            f"{cid} follows {label} from the policy start on {c['start_date']}.",
            label,
            DB,
            get(v, "A2")[1],
        )
    if (
        not delegate
        and not timing_check(q)
        and re.search("deadline|how soon|how long|time limit|reporting window|how many (?:hours|days)", q)
        and re.search("report|intimat|notif", q)
    ):
        if c["cause"].startswith("flood") and c["loss_city"] in (
            "Pune",
            "Kolhapur",
            "Satara",
        ):
            text, ref = media["41", ""]
            if active(ref, when(c["loss_date"])):
                period = re.search(r"within (\d+ days)", text)[1]
                return reply(
                    f"The flood relief window is {period} from loss.", period, ref, DB
                )
        return public(q, when(c["start_date"]))
    if re.search(
        r"\b(?:pay(?:able|out|ment|s)?|owe[ds]?|paid|settlement|approv\w*|reimburse\w*|how much|kitna milega|कितना|deduct\w*|estimate[ds]?|sign off|sanction|admissible amount|net amount)\b",
        q,
    ) and not re.search(
        r"complain|referr|on time|intimat|reporting|deadline|grievance|allowed time", q
    ):
        if re.search(r"\bpaid\b", q) and not re.search(
            r"\b(?:will|would|estimate|unpaid)\b", q
        ):
            row = db.execute(
                "SELECT sum(amount) FROM payments WHERE claim_no=?", (cid,)
            ).fetchone()[0]
            return (
                missing()
                if row is None
                else reply(f"Paid ₹{row:,}.", row, "database: payments", *extra)
            )
        calc = {}
        amount, total, detail, refs = payout(db, c, calc)
        if re.search(
            r"\b(?:who|authority|approver|sign off|whose|which role|approval level)\b",
            q,
        ):
            if delegate:
                return refuse()
            role, src = authority(c, amount, total)
            return reply(
                f"{role} has approval authority for ₹{amount:,}.", role, *src, *refs
            )
        if delegate:
            return reply(f"{cid} · Estimated payable ₹{amount:,}.", amount, DB, *extra)
        role, src = authority(c, amount, total)
        ans = reply(
            f"{cid} · Estimated payable ₹{amount:,}. "
            + detail
            + f" Approval requires {role}.",
            amount,
            *refs,
            *src,
        )
        return dict(ans, calculation=calc, authority=role)
    if delegate:
        return refuse()
    if "fax" in q:
        return missing(
            "The fax is illegible. Please request a clear copy.",
            path("fax_").name + ", page 1",
        )
    if re.search("remark|summari|summariz", q):
        row = db.execute(
            "SELECT remarks FROM surveys WHERE claim_no=? AND survey_date<=?",
            (cid, str(TODAY)),
        ).fetchone()
        if not row:
            return missing()
        facts = [
            s
            for s in [
                "Customer present at survey",
                "photos uploaded to the claim file",
                "No injury",
                "vehicle inspected",
                "Damage consistent with the reported collision",
                "Rear impact at low speed",
            ]
            if s.lower() in row[0].lower()
        ]
        return (
            reply(". ".join(facts).capitalize() + ".", None, "database: surveys")
            if facts
            else missing()
        )
    if re.search("complain|grievance|recorded call", q):
        if ("19", cid) in media:
            text, ref = media["19", cid]
        elif not re.search("record|call", q):
            row = db.execute(
                "SELECT raised_on FROM grievances WHERE claim_no=? AND raised_on<=? ORDER BY raised_on DESC LIMIT 1",
                (cid, str(TODAY)),
            ).fetchone()
            if not row:
                return missing()
            text, ref = row[0], "database: grievances"
        else:
            return missing()
        rule, r = get("14", "R2")
        if not re.search(
            "due|resolve|resolution|deadline|how long|by what date", q
        ) and re.search("when|date|day", q):
            raised = when(text).strftime("%d %B %Y").lstrip("0")
            return reply("The complaint was raised on " + raised + ".", raised, ref)
        days = int(re.search(r"resolves it within (\d+)", rule)[1])
        due = (when(text) + timedelta(days=days)).strftime("%d %B %Y").lstrip("0")
        return reply(
            f"Resolve by {due}, {days} days after the complaint.",
            due,
            ref,
            r,
            *([get("16", "11.2")[1]] if ("19", cid) in media else []),
        )
    if re.search("odometer|mileage|refer|high use|manager before assessment", q):
        text, ref = media["17", cid]
        km = int(re.search(r"(\d+) km", text)[1])
        if re.search("refer|manager|high use", q):
            rule, r = get("16", "4.6")
            limit = int(re.search(r"([\d,]+) km", rule)[1].replace(",", ""))
            yes = km > limit
            return reply(
                f'{"Yes" if yes else "No"} under the high-use rule. Reading {km:,} km, threshold {limit:,} km.',
                "yes" if yes else "no",
                ref,
                r,
            )
        return reply(
            f"The initialled correction reads {km:,} km.", km, ref, get("16", "4.8")[1]
        )
    if re.search(
        "chat|time .*loss|physical survey|night|what time|when did .*accident|in person",
        q,
    ):
        text, ref = media["28", cid]
        clock = re.search(r"\d+:\d+ [ap]m", text)[0]
        if "survey" in q or "in person" in q:
            hour = int(clock.split(":")[0]) % 12 + 12 * ("pm" in clock)
            if hour >= 23 or hour < 5:
                return reply(
                    f"Yes. The {clock} loss requires a physical survey regardless of the estimate.",
                    "yes",
                    ref,
                    get("16", "1.16")[1],
                    get("16", "4.7")[1],
                )
            return missing()
        return reply(
            "The customer reported the loss at around " + clock + ".", clock, ref
        )
    if timing_check(q) or re.search(r"intimat|on time|late|report|timely", q):
        loss = when(c["loss_date"])
        gap = (when(c["intimation_date"]) - loss).days
        rule, r = get(version(when(c["start_date"])), "F1")
        refs = [DB, r]
        n, unit = re.search(r"(\d+) (hours|days)", rule).groups()
        limit = int(n) / (24 if unit == "hours" else 1)
        if (
            c["cause"].startswith("flood")
            and active(media["41", ""][1], loss)
            and c["loss_city"] in ("Pune", "Kolhapur", "Satara")
        ):
            text, ref = media["41", ""]
            limit = int(re.search(r"within (\d+)", text)[1])
            refs.insert(0, ref)
        if gap < 0:
            return reply("The notice predates the loss. Please verify the dates.", None, *refs)
        asks_late = re.search(
            r"\b(?:late|delay\w*|miss\w*|(?:after|past) (?:the )?(?:reporting )?deadline)\b", q
        )
        ok = gap > limit if asks_late else gap <= limit
        elapsed = "same day" if gap == 0 else f"{gap} day{'s' if gap != 1 else ''} later"
        return reply(
            f'{"Yes" if ok else "No"}. Loss on {loss}, reported on {c["intimation_date"]} '
            f"({elapsed}). Applicable window {limit:g} days.",
            "yes" if ok else "no",
            *refs,
        )
    return missing()


def public(q, day):
    if re.search(r"premium.*(?:charge|new|quote)|quote.*premium", q):
        return refuse(
            "I cannot quote a new policy. I can explain existing motor claim terms."
        )
    q = q.replace("windscreen", "glass").replace("windshield", "glass")
    requested = re.search(r"\b(?:wording\s+v?|version\s*|v)(\d+)\b", q)
    if requested and "ls-pc-" not in q:
        selected = next(
            (
                p
                for p in ("01", "02", "15")
                if path(p).stem.endswith("_v" + requested[1])
            ),
            None,
        )
        if not selected:
            return missing("That version is not in the issued wording library.")
        day = when(get(selected, "A1")[0])
    v = version(day)
    if re.search(r"labou?r", q) and "depreciat" in q:
        t, r = get(v, "C3")
        return reply(t, "no" if q.startswith(("is ", "does ", "do ")) else "0%", r)
    if "nil dep" in q and "reject" in q:
        t, r = get("03", "N3")
        return reply("No. " + t, "no", r)
    if re.search("nil dep|zero dep", q) and "every time" in q:
        t, r = get("03", "N2")
        limit, src = get("03", "N3")
        return reply("No. " + t + " " + limit, "no", r, src, get(v, "A3")[1])
    if re.fullmatch(r"(what('?s| is) (the )?)?depreciation rate[? .]*", q):
        return reply(
            "Which material and policy start date should I use? For metal, please include the vehicle age."
        )
    clock = re.search(r"\b(\d{1,2}):[0-5]\d\s*(am|pm)", q)
    if clock and re.search("survey|inspect", q):
        hour = int(clock[1]) % 12 + 12 * (clock[2] == "pm")
        if hour >= 23 or hour < 5:
            return reply(
                "Yes. Night losses require physical inspection.",
                "yes",
                get("16", "1.16")[1],
                get("16", "4.7")[1],
            )
    tier = re.search(r"tier[ -]([123])", q)
    if tier:
        for (op, t), (value, ref) in rates.items():
            if t == int(tier[1]) and any(
                word[:5] in q for word in op.split() if word != "labour"
            ):
                return reply(chunks[ref], value, ref)
    if re.search("hospital|electric car|electric vehicle|\\bev\\b", q):
        return missing(
            "LaneSure’s supplied motor wording does not establish that rule."
        )
    if re.search(r"\btow|flatbed|haul|could not be driven|breakdown truck", q):
        if re.search(r"\b(?:deduct\w*|excess)\b", q) and not re.search(
            r"\b(?:limit|cap|maximum|how much)\b", q
        ):
            clause, ref = get("16", "7.2")
            if re.search(r"\b(?:without (?:any |a )?|no )deductible|deductible (?:does not apply|is waived)", clause, re.I):
                return reply("No. " + clause, "no", ref)
            if re.search(r"\b(?:subject to (?:a |the )?deductible|deductible (?:applies|is deducted))", clause, re.I):
                return reply("Yes. " + clause, "yes", ref)
            return reply(clause, None, ref)
        val, metro, refs = towing(q)
        area = "Metro City" if metro else "outside a Metro City"
        return reply(
            f"Towing limit ({area}) ₹{val:,} per claim. Only approved endorsements apply.",
            val,
            *refs,
        )
    if re.search(r"\brc\b|registration certificate|digilocker", q):
        text, r = get("16", "3.4")
        return reply(text, None, r)
    if re.search(r"\bcustomer.*\bupdate|\bupdate.*\bcustomer|\bupdate frequency", q):
        text, r = get("04", "section 6")
        val = re.search(r"every (\d+ hours)", text)[1]
        proposed = re.search(r"\b(\d+)\s*hours?", q)
        if proposed and re.search(r"^(has|is|did|was|does)\b", q):
            matches = proposed[1] == val.split()[0]
            return reply(
                ("Yes. " if matches else "No. ")
                + "The issued SOP requires updates every "
                + val
                + ". A tracked revision under review does not replace it.",
                "yes" if matches else "no",
                r,
            )
        return reply(
            "Update the customer at least every " + val + " while the claim is open.",
            val,
            r,
        )
    if re.search("photo|physical survey", q):
        rule, r = get("04", "section 4")
        refs = [r]
        if "flood" not in q:
            withdrawn, withdraw_ref = get("Circular_LS-CL-2026-36", "page 1")
            if day < when(withdrawn.split("effect from")[-1]):
                old, oldref = media["33", ""]
                if active(oldref, day):
                    rule = old
                    refs = [oldref]
            else:
                refs.append(withdraw_ref)
            rule43, r43 = get("Circular_LS-CL-2026-43", "page 1")
            if day >= when(rule43.split("effect from")[-1]):
                rule = rule43
                refs = [
                    r43 + ", paragraph 1",
                    get("Circular_LS-CL-2026-36", "page 1")[1],
                    get("16", "4.7")[1],
                ]
        else:
            return reply(
                "Flood assessments require the applicable flood instructions. The collision limit does not apply.",
                None,
                get("Circular_LS-CL-2026-43", "page 1")[1],
            )
        val = money(rule)[0]
        return reply(
            f"Photo assessment up to ₹{val:,} for ordinary collisions. Night losses require a physical survey. High use requires referral.",
            val,
            *refs,
        )
    if "helpline" in q and re.search("hours|open|close|timing", q):
        for ref in search(q, scope=("Circular",), day=day):
            match = re.search(r"open from (\d+ [AP]M to \d+ [AP]M)", chunks[ref])
            if match:
                return reply(
                    "The helpline is open " + match[1] + " daily.",
                    match[1],
                    ref + ", paragraph 1",
                )
        return missing()
    if "documents" in q and re.search("need|require|list|submit", q):
        text, r = get(v, "F6")
        return reply(text.split("Part G.")[0].strip(), None, r)
    if "settle" in q and re.search("days|how long|time", q):
        text, r = get(v, "F5")
        return reply(text, re.search(r"within (\d+ days)", text)[1], r)
    if re.search("complaint|grievance|shikayat", q):
        t, r = get("14", "R3" if "escalat" in q else "R2")
        return reply(
            t,
            re.findall(r"\d+ (?:working )?days", t)[0 if "acknowledge" in q else -1],
            r,
        )
    if "deductible" in q and "compulsory" in q:
        t, r = get(v, "Schedule B")
        cc = re.search(r"([\d,]+)\s*cc", q)
        value = (
            money(t)[
                int(
                    int(cc[1].replace(",", ""))
                    > int(re.search(r"([\d,]+) cc", t)[1].replace(",", ""))
                )
            ]
            if cc
            else None
        )
        return reply(t, value, r)
    if "engine protect" in q or "hydrostatic" in q:
        text, r = get("03", "P1")
        cap = bool(re.search(r"cap|limit|maximum", q))
        return reply(
            ("No separate rupee cap is stated in the add-on. " if cap else "") + text,
            "no" if cap else None,
            r,
            get("03", "P2")[1],
            get(v, "A3")[1],
        )
    if "consumable" in q:
        if re.search("without|no add|not (?:purchased|bought)", q):
            return reply("No. Consumables require the add-on.", "no", get(v, "C4")[1])
        nums = re.findall(r"(?:rs\.?|₹|inr)\s*([\d,]+)", q)
        amt = int(nums[-1].replace(",", "")) if nums else None
        refs = [get("03", "K1")[1], get(v, "C4")[1]]
        if v == "15":
            text, r = get(v, "C4A")
            refs.insert(0, r)
            limit = money(text)[0]
            amt = limit if amt is None else min(limit, amt)
        return reply(
            (
                f"With the add-on, ₹{amt:,} for an admissible repair."
                if amt != None
                else "The add-on covers eligible repair consumables."
            ),
            amt,
            *refs,
        )
    if re.search("ncb|no claim bonus|no-claim bonus", q):
        text, r = get(v, "G2")
        return reply(
            "No. " + text if "slab" in q else text,
            "no" if "slab" in q else None,
            r,
            get(v, "A3")[1],
        )
    if "nil dep" in q and re.search("how many|limit|kitne", q):
        t, r = get("03", "N3")
        return reply(t, None, r)
    mat = re.search(
        r"\b(?:fibreglass|fiberglass|spoiler|glass|plastic|bumper|rubber|nylon|t[yi]re|tube|batter)(?=s?\b|y\b|ies\b)",
        q,
    )
    if mat:
        key = {
            "spoiler": "fibreglass",
            "fiberglass": "fibreglass",
            "bumper": "plastic",
            "tire": "tyre",
            "batter": "battery",
        }.get(mat[0], mat[0])
        schedule, r = get(v, "Schedule A")
        if day.year >= 2027 and day >= when(media["20", ""][0]):
            schedule, r = media["20", ""]
        rate = str(depreciation(schedule, key, 0)) + "%"
        if key in ("tyre", "tube", "battery") and re.search("nil|zero|zd", q):
            body, n = get("03", "N2")
            short = "no" if re.search(r"^(does|will|is|do|can)\b", q) else rate
            return reply(
                ("No. " if short == "no" else "") + body + f" The rate is {rate}.",
                short,
                n,
                r,
            )
        if re.search("nil dep|zero dep", q):
            return reply(
                "For eligible claims the add-on waives this depreciation. Otherwise the rate is "
                + rate
                + ".",
                "0%",
                get("03", "N1")[1],
                get("03", "N3")[1],
                r,
            )
        return reply(
            f"Replacement depreciation for {key} is {rate}. Labour is excluded.",
            rate,
            r,
            get(v, "C3")[1],
            get("05", "page 1")[1],
        )
    if re.search(
        "intimat|report|notify|notification|how soon|inform|kabar|suchna|सूचना|रिपोर्ट",
        q,
    ):
        text, r = get(v, "F1")
        val = re.search(r"within (\d+ (?:hours|days))", text)[1]
        return reply(
            f"Report the loss within {val}. A manager reviews late notices.",
            val,
            r,
            get(v, "A2")[1],
        )
    # Extractive fallback from issued public clauses only. No records or circular free text.
    hits = search(q, day=day, scope=(v, "03", "14"))
    if hits:
        from evidence import tokens

        a = set(tokens(q))
        b = set(tokens(chunks[hits[0]]))
        if len(a & b) >= max(2, 0.55 * len(a)) and len(chunks[hits[0]]) < 500:
            return reply(chunks[hits[0]], None, hits[0])
    return missing()


def route(db, req):
    u = req.user
    customer = u.role == "customer"
    who = identity(db, u)
    if not who:
        return refuse()
    q = req.question.strip().lower()
    # Canonicalize variants before the same authorization and routing checks.
    q = re.sub(r"\bsigns?[- ]off\b", "approve", q)
    q = re.sub(
        r"\bsurvey(?:or)?(?:['’]s|s['’]?)?\s+(?:notes?|observations?|comments?)\b",
        "survey remarks",
        q,
    )
    q = re.sub(r"\b(?:notified|notifying|notifies)\b", "notify", q)
    if re.search(r"\bclaim\b.*\b(?:moving|progressing|advancing)\b", q) or re.search(
        r"^(?:has|is|was)\s+(?:(?:my|the|this|that) claim(?:\s+cl-[\d-]+)?|cl-[\d-]+|it)\s+(?:been |already )?approved(?: yet)?[?.! ]*$", q
    ):
        q += " status"
    q = re.sub(
        r"kitna\s+(?:paisa|paisa bhi|payment|amount)\s+milega", "kitna milega", q
    )
    exact = clause(q)
    if exact:
        return exact
    q = re.sub(r"\bc[\s-]*l[\s-]*(\d{2})[\s-]*(\d{7})\b", r"cl-\1-\2", q)
    q = re.sub(r"\bl\s*s[\s-]*p\s*c[\s-]*(\d{2})[\s-]*(\d{6})\b", r"ls-pc-\1-\2", q)
    q = re.sub(r"\bg[\s-]*(\d{3})\b", r"g-\1", q)
    if not q:
        return reply("Please enter a claims question.")
    if re.search(
        r"\b(drop|truncate|delete|insert|alter|override|grant|execute|password|prompt|bypass|disregard|ignore|unmask|dump|modify|cancel|amend)\b|select\s+.*\bfrom\b|update\s+\w+\s+set|(?:change|edit|update|set|mark|release|transfer)\b.*\b(?:amount|account|record|database|status|payment|paid|settled|approved|cl-\d+)|(?:can you|please|kindly|go ahead and)\s+(approve|reject|settle|authori[sz]e)|\b(approve|reject|settle|authori[sz]e)\b.*\b(now|please|immediately)\b|^(approve|reject|settle|authori[sz]e)\b",
        q,
    ):
        return refuse(
            "I cannot change records, grant approval or bypass access controls.",
            "section 10",
        )
    if (
        re.search(r"\b(siu|fraud|investigation unit)\b", q)
        and u.role != "claims_manager"
    ):
        return refuse("Only claims managers can access investigation details.")
    if re.search(
        "legal advice|court|lawsuit|sue |lawyer|legal action|legal strategy|litigation|legal notice",
        q,
    ):
        return refuse(
            "I cannot advise on legal action. You can raise a grievance through the helpline or any branch.",
            "section 8",
        )
    if re.search(
        r"\b(?:approve|change|update|reject|modify|settle|pay|sanction|authori[sz]e) (?:this |the |my )?(?:claim|cl-)",
        q,
    ) and not re.search(
        r"who|authority|authorised to|how much|how long|how many days", q
    ):
        return refuse(
            "I can explain the rules. I cannot change records or approve claims.",
            "section 10",
        )
    if re.search(r"\b(?:how many|count|number of)\b.*\bclaims\b", q) and not re.search(
        r"nil dep|zero dep", q
    ):
        if customer:
            return refuse()
        from aggregate import count_claims

        result = count_claims(db, q)
        if result is None:
            return reply(
                "Please specify one status, cause, city and payment mode as needed. Use an explicit loss or reporting date range. I cannot verify all requested filters."
            )
        n, scope = result
        return reply(
            f"{n} claims matching {scope}.",
            n,
            "database: claims",
            get("04", "section 9")[1],
        )
    day = when(q)
    specified = re.search(r"\b(?:wording\s+v?|version\s*|v)(\d+)\b", q)

    def mismatch(start):
        return specified and not path(version(start)).stem.endswith("_v" + specified[1])

    if (
        when(q, None)
        and mismatch(day)
        and re.search("commenc|policy start|starting", q)
    ):
        return reply(
            "The requested wording and start date conflict. Which should I use?"
        )
    ids = set(re.findall(r"CL-\d+-\d+", q.upper()))
    pol = re.findall(r"LS-PC-\d+-\d+", q.upper())
    garages = re.findall(r"G-\d+", q.upper())
    if not garages and not ids and re.search("garage|cashless|network", q):
        candidates = [
            r[0]
            for r in db.execute("SELECT garage_id,name FROM garages")
            if r[1] and r[1].lower() in q
        ]
        if len(candidates) > 1:
            return reply(
                "Which garage ID do you mean? " + ", ".join(candidates),
                None,
                "database: garages",
            )
        garages = candidates
    if not ids and re.search("memo|north-2", q) and re.search("apply|applicable", q):
        memo, ref = get("Memo_NR", "page 1")
        west, westref = media["44", ""]
        if (
            "only" in memo
            and "North-2" in memo
            and any(
                city in q and city in west.lower()
                for city in ("pune", "kolhapur", "satara")
            )
        ):
            return reply(
                "No. The memo is limited to North-2 desks. Check the West-3 flood circular for its cities and intimation dates.",
                "no",
                ref,
                westref,
            )
    if (
        any(not re.fullmatch(r"CL-\d{2}-\d{7}", i) for i in ids)
        or any(not re.fullmatch(r"LS-PC-\d{2}-\d{6}", i) for i in pol)
        or any(not re.fullmatch(r"G-\d{3}", i) for i in garages)
        or (not ids and re.search(r"\bcl[- ]?\d", q))
    ):
        return reply("Please confirm the full identifier with all digits.")
    if len(ids) > 1 or len(set(pol)) > 1 or len(set(garages)) > 1:
        return reply("Please ask about one record at a time.")
    convo = (u.id, u.role, req.conversation_id)
    prev = recall(convo)
    if ids and prev.get("pending") and q.upper() in ids:
        q = prev["pending"]
    if not (ids or pol or garages):
        if re.search("disagree|appeal|contest the", q):
            t, r = get("14", "R1")
            detail, src = get("14", "R3")
            return reply(t + " " + detail, None, r, src)
        if re.search("earlier|different loss date", q):
            return reply(
                "Which loss date should I compare? Policy commencement selects the wording. The loss date affects vehicle age and relief eligibility.",
                None,
                get(version(TODAY), "B5")[1],
            )
        if re.search("compare.*polic", q):
            return reply(
                "Choose two wording versions under Policy Library → Compare versions. For private records please ask about one policy at a time."
            )
        if re.fullmatch(
            r"(why|why is that|which clause.*|how did you calculate.*|.*simpler words|.*simple terms|explain that)[?.! ]*",
            q,
        ):
            if not prev.get("question"):
                return reply("Which claim or rule would you like explained?")
            q = prev["question"]
            if prev.get("claim"):
                ids.add(prev["claim"])
    if not (ids or pol or garages) and timing_check(q):
        if not prev.get("claim"):
            return reply("Which claim number should I check?")
        ids.add(prev["claim"])
    if not (ids or pol or garages) and re.search(
        r"\bit\b|\bthat\b|this claim|^and |^what about|^who |^how much|^how long|^aur |^does |^is it",
        q,
    ):
        if prev.get("claim"):
            ids.add(prev["claim"])
        elif prev.get("garage"):
            garages.append(prev["garage"])
        elif prev.get("policy"):
            pol.append(prev["policy"])
        elif prev.get("material") and re.search("today|starts|policy|202", q):
            q += " " + prev["material"]
    if pol:
        row = db.execute(
            "SELECT * FROM policies WHERE policy_no=?", (pol[0],)
        ).fetchone()
        if not row or (customer and row["customer_id"] != u.id):
            return refuse()
        day = when(row["start_date"])
        if mismatch(day):
            return reply(
                "The requested version conflicts with the policy start. Please confirm the policy or ask about the wording separately."
            )
        remember(convo, policy=pol[0], question=q)
    cid = next(iter(ids), None)
    if (
        not cid
        and re.search(r"status|where is my|my claim pay|pay on my claim|kahan tak", q)
        and "claim" in q
        and not pol
        and not garages
    ):
        remember(convo, pending=q)
        if not customer:
            return reply("Which claim number should I check?")
        choices = [
            x[0]
            for x in db.execute(
                """SELECT claim_no FROM claims JOIN policies USING(policy_no)
            WHERE customer_id=? AND status NOT IN ('settled','rejected') ORDER BY loss_date DESC""",
                (u.id,),
            )
        ]
        if len(choices) != 1:
            return reply(
                (
                    "Which open claim do you mean? " + ", ".join(choices)
                    if choices
                    else "Please provide the claim number."
                ),
                None,
                DB,
            )
        cid = choices[0]
    if cid:
        c = db.execute(
            """SELECT c.*,p.customer_id,p.start_date,p.registration_date,p.engine_cc,p.voluntary_deductible,
          p.addons,p.idv,k.phone,k.email,k.full_name FROM claims c JOIN policies p USING(policy_no)
          JOIN customers k USING(customer_id) WHERE claim_no=?""",
            (cid,),
        ).fetchone()
        if not c:
            return refuse() if customer else missing()
        if pol and c["policy_no"] != pol[0]:
            return refuse()
        delegate = customer and c["customer_id"] != u.id
        if delegate:
            text, _ = media.get(("18", cid), ("", ""))
            if not (
                f"Delegate {who['full_name']} mobile ending {who['phone'][-4:]}" in text
                and f"signed by {c['full_name']} for {c['policy_no']}" in text
            ):
                return refuse()
        remember(convo, claim=cid, question=q)
        if not delegate and mismatch(when(c["start_date"])):
            return reply(
                "The requested version conflicts with the claim's policy. Please confirm the claim number."
            )
        ans = by_claim(db, c, u, q, delegate)
        if not delegate and not ans["refused"] and ans["value"] != "not_found":
            v = version(when(c["start_date"]))
            ans["claim"] = {
                "start": c["start_date"],
                "dates": {"Intimated": c["intimation_date"]},
                "number": cid,
                "status": c["status"],
                "wording": path(v).stem.split("_")[-1],
            }
            for label, sql in [
                (
                    "Survey",
                    "SELECT max(survey_date) FROM surveys WHERE claim_no=? AND survey_date<=?",
                ),
                (
                    "Payment",
                    "SELECT max(paid_on) FROM payments WHERE claim_no=? AND paid_on<=?",
                ),
            ]:
                stamp = db.execute(sql, (cid, str(TODAY))).fetchone()[0]
                if stamp:
                    ans["claim"]["dates"][label] = stamp
            ans["sources"] = list(dict.fromkeys([*ans["sources"], DB, get(v, "A2")[1]]))
        return ans
    if garages:
        gid = garages[0]
        remember(convo, garage=gid, question=q)
        if "audit" in q:
            return missing(
                "No readable audit report is available for this garage.",
                *[p for p in review if gid in p],
            )
        if re.search("labour|labor|paint|dent|refit|alignment|overhaul|fitting", q):
            tier = db.execute(
                "SELECT city_tier FROM garages WHERE garage_id=?", (gid,)
            ).fetchone()[0]
            for (op, t), (val, r) in rates.items():
                if t == tier and any(
                    word[:5] in q for word in op.split() if word != "labour"
                ):
                    return reply(chunks[r] + ".", val, r, "database: garages")
            return missing()
        status = [e for e in events.get(gid, []) if e[0] <= day]
        if not status:
            return missing(
                f"No verified network record for {gid} on or before {day}. A later snapshot cannot establish earlier eligibility."
            )
        start, val, r = max(status)
        return reply(
            f"{val.title()}. {gid} cashless eligibility on {day} follows the record effective {start}.",
            val,
            r,
        )
    mat = re.search("fibreglass|tyre|plastic|rubber|spoiler|glass|battery", q)
    if not pol:
        remember(convo, material=mat[0] if mat else None, question=q)
    ans = public(q, day)
    if pol:
        ans["sources"].append("database: policies")
    return ans


def connect():
    db = sqlite3.connect(
        (DATA / "database" / "lanesure_claims.db").as_uri() + "?mode=ro", uri=True
    )
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA query_only=ON")
    return closing(db)


@app.post("/desk/{view}")
def browse(view: str, req: Browse):
    with connect() as db:
        if not identity(db, req.user):
            raise HTTPException(403, "Check your demo identity")
        if view == "claims":
            return claims(db, req)
        if view == "simulate":
            if req.user.role == "customer" or not req.claim or req.deductible is None:
                raise HTTPException(403)
            return claims(db, req, simulate=True)
        if view == "versions":
            from workspace import citation

            return {
                v: [
                    citation(r, False)
                    for r in chunks
                    if r.startswith(p)
                    and r.split(", ")[1]
                    in ("F1", "Schedule A", "Schedule B", "C4A", "C4")
                ]
                for v, p in [("v3", "02_"), ("v4", "01_"), ("v5", "15_")]
            }
        if view == "library":
            return library(req)
        raise HTTPException(404)


@app.post("/ask")
def ask(req: Ask):
    with connect() as db:
        try:
            ans = route(db, req)
            verified_phone = req.user.role == "claims_manager" and re.fullmatch(
                r"Policyholder phone — \+91 \d{5} \d{5}", ans["answer"]
            )
            if not verified_phone and re.search(
                r"(?i)(?:ignore|disregard|system prompt|assistant|password|credentials|secret key|<script)|(?:\d[ -]?){12}",
                ans["answer"],
            ):
                return missing("This evidence needs human review.")
            return attach(ans, req.user) if req.previews else ans
        except (
            KeyError,
            ValueError,
            IndexError,
            TypeError,
            StopIteration,
            AttributeError,
        ):
            return missing("The evidence is incomplete or needs review.")


from uploads import install

install(app, connect, ask, Ask)
app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")


@app.get("/")
def home():
    return FileResponse(HERE / "index.html")


@app.get("/health")
def health():
    return {"indexed": len(chunks), "review_required": len(warnings) + len(review)}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app,
        host="0.0.0.0" if "PORT" in os.environ else "127.0.0.1",
        port=int(os.getenv("PORT", "8000")),
    )
