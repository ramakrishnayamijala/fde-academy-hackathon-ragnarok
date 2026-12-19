from playwright.sync_api import sync_playwright, expect
from pathlib import Path
import uuid
import base64, sys

url = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://127.0.0.1:8000"
root = Path("demo_documents")
with sync_playwright() as w:
    browser = w.chromium.launch()
    p = browser.new_page(viewport={"width": 1366, "height": 868})
    p.set_default_timeout(15000)
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.goto(url)

    def put(name):
        p.set_input_files("#picker", root / ("Sample_" + name + ".pdf"))
        expect(p.locator("#fileStatus")).to_contain_text("Extracted · Sample_" + name)

    def ask(q, s):
        if p.locator("#files").is_visible():
            p.click("#closeFiles")
        p.fill("#q", q)
        p.click("#send")
        expect(p.locator("article").last).to_contain_text(s)

    expect(p.locator("#composer #attach:visible + #mic")).to_be_visible()
    for target in ["#scroll", "#composer"]:
        sample = root / "Sample_Garage_Repair_Estimate.pdf"
        transfer = p.evaluate_handle(
            """([name,data])=>{
          const dt=new DataTransfer()
          dt.items.add(new File([Uint8Array.from(atob(data),c=>c.charCodeAt(0))],name,{type:'application/pdf'}))
          return dt
        }""",
            [sample.name, base64.b64encode(sample.read_bytes()).decode()],
        )
        for event in ["dragover", "drop"]:
            p.dispatch_event(target, event, {"dataTransfer": transfer})
        expect(p.locator("#fileDetail")).to_contain_text(
            "Repair estimate", timeout=15000
        )
        p.click("#clearDocs")
        p.click("#closeFiles")
    p.click("#attach")
    put("Garage_Repair_Estimate")
    expect(p.locator("#fileDetail")).to_contain_text("Repair estimate")
    ask("What is the total repair estimate?", "25,600")
    expect(p.locator("#activeDoc")).to_contain_text("Sample_Garage_Repair_Estimate.pdf")
    expect(p.locator("article").last).to_contain_text(
        "Sample_Garage_Repair_Estimate.pdf · Page 1"
    )
    ask("How much might LaneSure reimburse?", "19,940")
    h = p.evaluate("uploadState.headers")
    doc = p.evaluate("uploadState.selected")
    for extra in [
        {"X-Room": str(uuid.uuid4())},
        {"X-User": "ST-031", "X-Role": "claims_manager"},
    ]:
        assert (
            p.request.post(
                url + "/documents/view", headers=h | extra, data={"id": doc}
            ).status
            == 404
        )
    p.click("#activeDoc")
    p.get_by_text("Remove", exact=True).first.click()
    expect(p.locator("#fileList")).to_be_empty()
    assert (
        p.request.post(url + "/documents/view", headers=h, data={"id": doc}).status
        == 404
    )
    put("Incomplete_Motor_Claim")
    expect(p.locator("#fileDetail")).to_contain_text("Additional documents required")
    ask("What should I submit next?", "Driving licence")
    p.click("#activeDoc")
    p.click("#clearDocs")
    put("Motor_Claim_Form")
    expect(p.locator("#fileDetail")).to_contain_text("Ready for human assessment")
    p.screenshot(path="screenshots/upload-ready.png")
    ask("Which clause applies?", "C1")
    p.click("#activeDoc")
    p.set_input_files(
        "#picker",
        [
            root / "Sample_Garage_Repair_Estimate.pdf",
            root / "Sample_Conflicting_Garage_Invoice.pdf",
        ],
    )
    expect(p.locator("#fileDetail table")).to_contain_text("28600")
    expect(p.locator("#fileDetail")).to_contain_text("Manual review required")
    p.locator("#fileDetail table").scroll_into_view_if_needed()
    p.screenshot(path="screenshots/upload-comparison.png")
    ask("Does the invoice match the claim?", "25600")
    p.click("#activeDoc")
    p.click("#clearDocs")

    def raw(name, content, mime="text/plain"):
        p.set_input_files("#picker", dict(name=name, mimeType=mime, buffer=content))

    raw("travel.txt", b"Travel insurance claim CL-26-0001847")
    expect(p.locator("#fileDetail")).to_contain_text(
        "Outside supported insurance scope"
    )
    ask("Is this covered?", "Outside LaneSure")
    p.click("#activeDoc")
    raw("bad.pdf", b"bad data", "application/pdf")
    expect(p.locator("#fileList")).to_contain_text("Failed")
    p.click("#clearDocs")
    p.click("#closeFiles")
    for mode in ["Dark", "Light"]:
        for accent in ["rose", "teal"]:
            p.select_option("#palette", mode)
            p.click("#" + accent)
            p.select_option("#density", "Compact" if accent == "teal" else "Comfort")
            p.reload()
            assert p.locator("body").get_attribute("data-accent") == accent
            assert p.locator("#" + accent).get_attribute("aria-pressed") == "true"
            assert p.input_value("#palette") == mode
            p.screenshot(path=f"screenshots/{mode.lower()}-{accent}.png")
            p.click("#attach")
            put("Garage_Repair_Estimate")
            expect(p.locator("#fileDetail")).to_contain_text("25600")
            p.locator("#fileDetail input").last.fill("25100")
            p.keyboard.press("Tab")
            expect(p.locator("#fileDetail")).to_contain_text("Corrected")
            p.click("#clearDocs")
            p.click("#closeFiles")
    assert not errors, errors
    print("Upload, citations, payout, isolation and deletion passed")
    browser.close()
