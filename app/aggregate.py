"""Narrow count grammar. Every unconsumed qualifier requires clarification."""

import re, calendar
from datetime import date
from evidence import when


def count_claims(db, question):
    q = question.lower().strip(" ?!.")
    filters = []
    args = []
    labels = []

    def add(column, value, op="="):
        filters.append(f"{column} {op} ?")
        args.append(value)
        labels.append(f"{column.replace('_',' ')} {op} {value}")

    def consume(pattern):
        nonlocal q
        q, n = re.subn(r"\b(?:" + pattern + r")\b", " ", q)
        return bool(n)

    def choices(column, variants):
        matched = [v for v, pattern in variants if consume(pattern)]
        if len(matched) > 1:
            raise ValueError
        if matched:
            add(column, matched[0])

    try:
        choices(
            "status",
            [
                (
                    "referred",
                    r"referred|(?:awaiting|waiting for|pending)(?: a)? (?:claims )?manager",
                ),
                (
                    "intimated",
                    r"intimated|(?:waiting for|awaiting|pending)(?: a)? survey",
                ),
                *[
                    (s, s)
                    for s in ("approved", "surveyed", "assessed", "settled", "rejected")
                ],
            ],
        )
        choices(
            "mode", [("cashless", "cashless"), ("reimbursement", "reimbursements?")]
        )
        if consume("flood engine|engine flood|flood_engine"):
            add("cause", "flood_engine")
        elif consume("flood body|body flood|flood_body"):
            add("cause", "flood_body")
        elif consume("flood|flooding|floods"):
            add("cause", "flood%", "LIKE")
        elif consume("collision|collisions"):
            add("cause", "collision")
        cities = sorted(
            (r[0] for r in db.execute("SELECT DISTINCT loss_city FROM claims")),
            key=len,
            reverse=True,
        )
        choices("loss_city", [(c, re.escape(c.lower())) for c in cities])
        for column, pattern in [
            ("garage_id", r"g-\d{3}"),
            ("policy_no", r"ls-pc-\d{2}-\d{6}"),
        ]:
            m = re.search(pattern, q)
            if m:
                add(column, m[0].upper())
                consume(m[0])
        col = (
            "intimation_date"
            if consume("reported|filed|intimation date")
            else "loss_date"
        )
        dates = re.findall(r"\b(?:\d{4}-\d\d-\d\d|(?:\d{1,2} )?[a-z]+ \d{4}(?!-))\b", q)
        if dates:
            if len(dates) > 2:
                return None
            bounds = []
            for token in dates:
                start = when(token, None)
                if start is None:
                    return None
                end = (
                    start.replace(day=calendar.monthrange(start.year, start.month)[1])
                    if token[0].isalpha()
                    else start
                )
                bounds.append((start, end))
                consume(token)
            if len(bounds) == 2:
                if (
                    not consume("between|from|to|through")
                    or bounds[0][0] > bounds[1][1]
                ):
                    return None
                consume("to|through")
                add(col, str(bounds[0][0]), ">=")
                add(col, str(bounds[1][1]), "<=")
            elif consume("since|from"):
                add(col, str(start), ">=")
            elif consume("before"):
                add(col, str(start), "<")
            elif consume("after"):
                add(col, str(end), ">")
            else:
                add(col, str(start), ">=")
                add(col, str(end), "<=")
        consume(
            "how|many|claims?|count|number|of|are|have|has|been|were|is|the|currently|still|sitting|in|from|for|a|so far|queue|total|and|at|on|by|garage|policy|mode|loss date|with|show|me|please|status"
        )
        if q.strip(" ,"):
            return None
        sql = "SELECT count(*) FROM claims" + (
            " WHERE " + " AND ".join(filters) if filters else ""
        )
        return db.execute(sql, args).fetchone()[0], ", ".join(labels) or "all records"
    except ValueError:
        return None
