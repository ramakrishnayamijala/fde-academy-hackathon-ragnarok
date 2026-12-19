from playwright.sync_api import sync_playwright
from pathlib import Path

with sync_playwright() as w:
    b = w.chromium.launch()
    for width, height in [
        (1920, 1080),
        (1536, 864),
        (1366, 768),
        (1280, 720),
        (768, 1024),
        (390, 844),
    ]:
        p = b.new_page(
            viewport=dict(width=width, height=height), reduced_motion="reduce"
        )
        p.set_default_timeout(5000)
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.goto("http://127.0.0.1:8000/")
        assert not p.locator("#palette,#accents").count()
        assert p.locator("#theme").get_attribute("aria-pressed") == "true"
        for dark, compact in [
            (True, False),
            (False, False),
            (False, True),
            (True, True),
        ]:
            for key, value in [("theme", dark), ("density", compact)]:
                if (
                    p.locator("#" + key).get_attribute("aria-pressed")
                    != str(value).lower()
                ):
                    p.click("#" + key)
            p.reload()
            assert p.evaluate("document.body.classList.contains('dark')") == dark
            assert p.evaluate("document.body.classList.contains('compact')") == compact
            p.locator("#samples button").nth(1).click()
            p.wait_for_selector(".amount")
            assert not errors, errors
            assert p.evaluate(
                """['bar','scroll','composer','messages'].every(k=>{const e=document.getElementById(k);return e.scrollWidth<=e.clientWidth+1}) && document.body.scrollWidth<=innerWidth && document.querySelector('footer').getBoundingClientRect().bottom<=document.querySelector('#bar').getBoundingClientRect().top+1"""
            ), (width, dark, compact)
            if width == 1536 and dark:
                p.screenshot(
                    path="screenshots/"
                    + ("compact" if compact else "comfortable")
                    + ".png"
                )
        if width == 1366:
            p.locator(".chips button").first.click()
            p.get_by_text("What if my deductible changed?").click()
            p.locator("article input").fill("5000")
            p.get_by_role("button", name="Compare", exact=True).click()
            p.wait_for_selector('article output:text("Hypothetical")')
            p.click("#present")
            p.click("#present")
        if width == 1366:
            p.click("#library")
            p.get_by_text("Compare versions", exact=True).click()
            p.wait_for_selector(".compare details")
            p.click("#closeView")
            p.click("#demos")
            p.get_by_text("Document conflict · Executive").click()
            p.wait_for_selector(".conflict")
            p.screenshot(path="screenshots/conflict.png")
        print(width, "passed")
        p.close()
    b.close()
