"""Browser regression tests. Simulated voice events do not test hardware."""

from playwright.sync_api import sync_playwright
import sys

url = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000/"
with sync_playwright() as w:
    browser = w.chromium.launch()
    errors = []
    for mobile in (False, True):
        p = browser.new_page(
            viewport=(
                {"width": 390, "height": 844}
                if mobile
                else {"width": 1440, "height": 960}
            )
        )
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.set_default_timeout(6000)
        p.goto(url)
        p.wait_for_selector("#samples button")

        def snap(name):
            assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
            p.screenshot(path="screenshots/" + name + ".png")

        def ask(q):
            p.fill("#q", q)
            p.press("#q", "Enter")
            p.wait_for_selector("#send:enabled")
            return p.locator("article").last.inner_text()

        if mobile:
            snap("mobile")
            p.click("#menu")
            p.click("#new")
            assert "48 hours" in ask("When must I report an accident?")
            snap("mobile-reply")
            p.close()
            continue
        snap("desktop")
        p.locator("#samples button").nth(1).click()
        p.wait_for_selector("details")
        assert "1,09,200" in p.inner_text("article")
        snap("estimate")
        assert "Claims Manager" in ask("Who can approve it?")
        p.click("#new")
        p.click("#history button")
        assert p.locator("article").count() == 2
        p.select_option("#role", "customer")
        assert not p.locator("article").count()
        assert "Access restricted" in ask("Status of CL-26-0001378?")
        snap("refusal")
        p.select_option("#role", "claims_executive")
        assert "162,400" in ask("Mileage for CL-26-0002811?")
        snap("evidence")
        p.click("#options")
        snap("voice-settings")
        p.click("#done")
        p.add_init_script("""window.SpeechRecognition=class {
          start(){window.fake=this;this.onstart()} abort(){} stop(){this.onend()}
        };window.speechSynthesis.speak=u=>{window.lastSpeech=u;u.onstart()}""")
        p.reload()
        assert (
            p.evaluate("spoken('₹1,09,200')")
            == "one lakh nine thousand two hundred rupees"
        )
        for raw, want in [
            ("C L two six triple zero three eight nine five", "CL-26-0003895"),
            ("L S P C 26 015836", "LS-PC-26-015836"),
            ("G one one four", "G-114"),
        ]:
            assert p.evaluate("s=>normalize(s).text", raw) == want
        p.click("#mic")
        p.evaluate("fake.onerror({error:'not-allowed'})")
        assert "Allow" in p.inner_text("#notice")
        p.click("#mic")
        p.evaluate("fake.onend()")
        assert p.inner_text("#state") == "Error"

        def dictate(s):
            p.click("#mic")
            p.evaluate(
                """s=>{let row=[{transcript:s}];fake.onresult({results:[row]});
                row.isFinal=true;fake.onresult({results:[row]});fake.onend()}""",
                s,
            )

        dictate("claim one two")
        assert "confirm" in p.inner_text("#notice")
        p.click("#new")
        p.click("#options")
        p.check("#loop")
        p.select_option("#language", "hi-IN")
        p.click("#done")
        dictate("What is payable on C L two six triple zero three eight nine five")
        p.wait_for_selector("body[data-state=Speaking] details")
        assert p.evaluate(
            "fake.lang==='hi-IN' && !rec && lastSpeech.text.includes('one lakh')"
        )
        p.evaluate("lastSpeech.onpause()")
        assert p.inner_text("#state") == "Paused"
        p.evaluate("lastSpeech.onresume()")
        assert p.inner_text("#state") == "Speaking"
        p.evaluate("lastSpeech.onend()")
        p.wait_for_selector("body[data-state=Listening]")
        p.click("#stop")
        p.click("#mute")
        assert p.get_attribute("#mute", "title") == "Unmute speech"
        p.close()
    assert not errors, errors
    browser.close()
    print("Desktop, mobile, access reset, history and simulated voice checks passed")
