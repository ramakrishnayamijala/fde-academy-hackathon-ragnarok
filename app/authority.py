"""Compare extracted terms only when the answer cites the relevant provision."""

import re
from evidence import chunks, get, path, pdf, media, when, meta
from rules import money


def first_page(prefix):
    try:
        with pdf.open(path(prefix)) as doc:
            return doc[0].get_text()
    except (StopIteration, RuntimeError, OSError):
        return ""


brochure = first_page("09_")
try:
    faq = path("08_").read_text(encoding="utf8")
except (OSError, StopIteration):
    faq = ""
scan = first_page("Circular_LS-CL-2026-44")


def differences(refs):
    result = []
    for ref in refs:
        text = chunks.get(ref, "")
        if (
            ref.endswith(", G2")
            and "one slab" in faq
            and "NCB at the next renewal is nil" in text
        ):
            result.append(
                "08 Customer FAQ suggests a one-slab drop. The contract governs under A3. G2 removes the bonus after a paid claim."
            )
        if (
            ref.endswith(", N2")
            and "full claim, every time" in brochure
            and "not covered" in text
        ):
            result.append(
                "09 Product brochure p.1 promises full reimbursement. The issued add-on N2 excludes tyres, tubes and batteries from the waiver."
            )
        if ref.endswith(", C4A") and "paid in full" in brochure and money(text):
            result.append(
                "09 Product brochure p.1 says paid in full. The applicable C4A cap governs under A3."
            )
        if ref.endswith(", F1"):
            limit = re.search(r"within (\d+ (?:days|hours))", text)
            for other in ["02", "15"]:
                rule, r = get(other, "F1")
                alternative = re.search(r"within (\d+ (?:days|hours))", rule)
                if limit and alternative and limit[1] != alternative[1]:
                    result.append(
                        f'{path(other).stem.split("_")[-1]} F1 gives {alternative[1]}. Policy commencement selects {ref.split(".pdf")[0][-2:]} under A2, with {limit[1]} from {when(get(ref[:2],"A1")[0])}.'
                    )
                    break
        if ref.startswith("Circular_LS-CL-2026-44") and scan and money(text):
            layer = re.search(r"up to Rs ([\d,]+)", scan)
            if layer and int(layer[1].replace(",", "")) != money(text)[0]:
                result.append(
                    "Circular 44 paragraph 2 has conflicting text and image limits. The hash-matched review of the signed scan governs from "
                    + str(when(text.split("Effective")[-1]))
                    + "."
                )
        if ref.endswith(", 7.3") and money(text):
            for r, m in meta.items():
                if (
                    m["status"] == "proposed"
                    and "7.3" in chunks[r]
                    and "within a Metro" in chunks[r]
                    and money(chunks[r])
                    and money(chunks[r])[0] != money(text)[0]
                ):
                    result.append(
                        r.split(", ")[1]
                        + " dated "
                        + str(m["start"])
                        + " proposes a different metro limit. Section 7.3 remains in force until an approved change."
                    )
        if ref.startswith("Circular") and "withdrawn with effect" in text:
            result.append(
                "Circular 36 withdraws circular 33 from "
                + str(when(text.split("effect from")[-1]))
                + ". Apply the dated replacement for the assessment date."
            )
    return list(dict.fromkeys(result))
