"""Computations use retrieved clauses, integer paise and read-only evidence."""

import re
from datetime import date
from evidence import TODAY, get, when, media, chunks, version, active, meta


def money(t):
    return [int(x.replace(",", "")) for x in re.findall(r"₹\s*([\d,]+)", t)]


def age(start, end):
    a, b = when(start), when(end)
    return 12 * (b.year - a.year) + b.month - a.month - (b.day < a.day)


def depreciation(schedule, material, months):
    rates = list(map(int, re.findall(r"(\d+)%", schedule)))
    if material == "metal":
        return next(
            r
            for bound, r in zip([6, 12, 24, 36, 48, 60, 120, 9999], rates[3:])
            if months <= bound
        )
    return {
        "glass": 0,
        "fibreglass": rates[2],
        "tyre": rates[1],
        "battery": rates[1],
        "tube": rates[1],
        "rubber": rates[0],
        "nylon": rates[0],
        "plastic": rates[0],
    }[material]


def payout(db, c, breakdown=None):
    v = version(when(c["start_date"]))
    schedule, sa = get(v, "Schedule A")
    deduct, sb = get(v, "Schedule B")
    boundary = int(re.search(r"([\d,]+) cc", deduct)[1].replace(",", ""))
    compulsory = money(deduct)[int(c["engine_cc"] > boundary)]
    voluntary = c["voluntary_deductible"]
    refs = ["database: claims, policies, claim_items", get(v, "A2")[1], sb]
    items = db.execute(
        "SELECT * FROM claim_items WHERE claim_no=?", (c["claim_no"],)
    ).fetchall()
    gross = (
        sum(x["part_cost"] + x["labour_cost"] for x in items)
        if items
        else c["estimate_amount"]
    )
    threshold = int(re.search(r"(\d+)%", get(v, "C7")[0])[1])
    total = gross * 100 > threshold * c["idv"]
    if breakdown is None:
        breakdown = {}
    breakdown.update(repair_estimate=gross, compulsory=compulsory, voluntary=voluntary)
    if total:
        breakdown["insured_value"] = c["idv"]
        base = c["idv"]
        refs.append(get(v, "C7")[1])
        detail = f"Total loss. Repairs ₹{gross:,} exceed {threshold}% of IDV ₹{base:,}."
    else:
        if not items:
            raise ValueError("no assessed items")
        refs.extend([sa, get(v, "C8")[1]])
        addons = c["addons"].split(",")
        prior = db.execute(
            """SELECT count(*) FROM claims WHERE policy_no=? AND status!='rejected'
            AND (intimation_date,claim_no)<(?,?)""",
            (c["policy_no"], c["intimation_date"], c["claim_no"]),
        ).fetchone()[0]
        months = age(c["registration_date"], c["loss_date"])
        if months < 0:
            raise ValueError("registration follows loss")
        count = re.search(r"first (\w+)", get("03", "N3")[0])[1].lower()
        allowance = (
            int(count) if count.isdigit() else {"one": 1, "two": 2, "three": 3}[count]
        )
        zd = "ZD" in addons and prior < allowance
        note = ""
        if "ZD" in addons:
            refs.extend(get("03", k)[1] for k in ("N2", "N3", "N4"))
            note = f" Nil Dep claim #{prior+1}."
            if prior >= allowance:
                note += " Annual allowance exhausted."
            if age(c["registration_date"], c["start_date"]) > 60:
                note += " Verify recorded Nil Dep eligibility with a manager due to vehicle age."
        parts = labour = cons = dep = 0
        for x in items:
            if x["category"] == "consumable":
                refs.append(get(v, "C4")[1])
                if "CON" in addons:
                    cons += x["part_cost"]
                    refs.append(get("03", "K1")[1])
                continue
            if x["category"] == "engine" and c["cause"] == "flood_engine":
                refs.extend([get(v, "E4")[1], get("03", "P1")[1]])
                if "EP" not in addons:
                    continue
            mat = x["material"]
            parts += x["part_cost"]
            labour += x["labour_cost"]
            if when(c["start_date"]) >= date(2027, 1, 1) and mat != "metal":
                schedule_new, ref = media["20", ""]
                refs.append(ref)
            else:
                schedule_new = schedule
            if x["action"] == "replace" and (
                not zd or mat in ("tyre", "tube", "battery")
            ):
                dep += x["part_cost"] * depreciation(schedule_new, mat, months)
        if cons and v == "15":
            cap, ref = get(v, "C4A")
            cons = min(cons, money(cap)[0])
            refs.append(ref)
        breakdown.update(
            parts=parts, labour=labour, consumables=cons, depreciation=dep / 100
        )
        base = (100 * (parts + labour + cons) - dep + 50) // 100
        detail = f"Parts ₹{parts:,} less depreciation ₹{dep/100:,.2f}, plus labour ₹{labour:,} and covered consumables ₹{cons:,}.{note}"
    amount = max(0, base - compulsory - voluntary)
    breakdown["payable"] = amount
    return (
        amount,
        total,
        f"{detail} Deduct ₹{compulsory:,} compulsory and ₹{voluntary:,} voluntary.",
        refs,
    )


def region_cities(section):
    definition, ref = get("16", section)
    listing = definition.partition("made up of ")[2].partition(".")[0]
    return {
        s.strip().casefold() for s in re.split(r",|\band\b", listing) if s.strip()
    }, ref


def authority(c, amount, total):
    body, ref = get("04", "section 5")
    limits = money(body)
    refs = [ref]
    if c["cause"].startswith("flood"):
        day = when(c["intimation_date"])
        city = c["loss_city"].strip().casefold()
        west, west_ref = region_cities("1.23")
        north, north_ref = region_cities("1.24")
        if city in west:
            body, ref = media["44", ""]
            if active(ref, day) and TODAY >= when(body.split("Effective")[-1]):
                limits = money(body)
                refs.insert(0, ref)
                refs.append(west_ref)
        elif city in north:
            body, ref = get("Memo_NR", "page 1")
            if day >= when(body.split("on or after")[-1]):
                limits[0] = money(body)[0]
                refs.insert(0, ref)
                refs.append(north_ref)
    role = (
        "Head of Claims"
        if total or amount > limits[1]
        else "Claims Manager" if amount > limits[0] else "Claims Executive"
    )
    return role, refs


def towing(q):
    definition, d = get("16", "1.14")
    cities = (
        definition.split("area:")[1].split(".")[0].replace(" and ", ", ").split(", ")
    )
    metro = (
        any(re.search(r"\b" + city.lower() + r"\b", q) for city in cities)
        and "outside" not in q
    )
    body, b = get("16", "7.3")
    limits = money(body)
    refs = [b, d]
    for ref, text in sorted(
        chunks.items(), key=lambda pair: meta[pair[0]]["start"] or date.min
    ):
        if "Annexure C E-" in ref and "7.3" in text and active(ref, when(q)):
            limits[int("outside" in text)] = money(text)[0]
            refs.append(ref)
    return limits[int(not metro)], metro, refs
