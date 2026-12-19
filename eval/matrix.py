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
        for theme in ["Light", "Dark"]:
            for density in ["Comfort", "Compact"]:
                p.select_option("#palette", theme)
                p.select_option("#density", density)
                p.reload()
                assert (
                    p.input_value("#palette") == theme
                    and p.input_value("#density") == density
                )
                p.locator("#samples button").nth(1).click()
                p.wait_for_selector(".amount")
                assert not errors, errors
                assert p.evaluate(
                    """['bar','scroll','composer','messages'].every(k=>{const e=document.getElementById(k);return e.scrollWidth<=e.clientWidth+1}) && document.body.scrollWidth<=innerWidth && document.querySelector('footer').getBoundingClientRect().bottom<=document.querySelector('#bar').getBoundingClientRect().top+1"""
                ), (width, theme, density)
                if width == 1536 and theme == "Dark" and density == "Compact":
                    p.screenshot(path="screenshots/compact.png")
                if width == 1366 and density == "Compact":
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
