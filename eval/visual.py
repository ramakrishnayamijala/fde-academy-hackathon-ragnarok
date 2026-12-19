"""Exercise responsive components on the live local service."""

from playwright.sync_api import sync_playwright
from pathlib import Path

with sync_playwright() as w:
    browser = w.chromium.launch()
    for width, height in [(1920, 1080), (1366, 768), (390, 844)]:
        p = browser.new_page(
            viewport=dict(width=width, height=height), reduced_motion="reduce"
        )
        p.set_default_timeout(5000)
        errors = []
        p.on("pageerror", lambda err: errors.append(str(err)))
        p.goto("http://127.0.0.1:8000")
        p.wait_for_selector("#samples button")

        def snap(name):
            assert not errors, errors
            assert p.evaluate(
                "document.documentElement.scrollWidth<=innerWidth && ['scroll','composer'].every(id=>document.getElementById(id).scrollWidth<=document.getElementById(id).clientWidth+1)"
            )
            p.screenshot(path=f"screenshots/{name}-{width}.png")

        snap("welcome")
        p.select_option(
            "#palette",
            (
                "Light"
                if p.evaluate("document.body.classList.contains('dark')")
                else "Dark"
            ),
        )
        snap("dark")
        p.select_option(
            "#palette",
            (
                "Light"
                if p.evaluate("document.body.classList.contains('dark')")
                else "Dark"
            ),
        )
        p.locator("#samples button").first.click()
        p.wait_for_selector(".timeline")
        snap("status")
        p.locator(".chips button").last.click()
        p.wait_for_selector("#context .sourceCard[open]")
        snap("citation")
        if width == 390:
            p.click("#closeEvidence")
        p.locator(".follow button").first.click()
        p.wait_for_selector(".amount")
        snap("payment")
        p.select_option(
            "#palette",
            (
                "Light"
                if p.evaluate("document.body.classList.contains('dark')")
                else "Dark"
            ),
        )
        snap("assessment-dark")
        if width == 1366:
            for name in ["claims", "library"]:
                p.click("#" + name)
                if name == "claims":
                    p.wait_for_selector("#results .result")
                    p.click("#pager button")
                    p.fill("#term", "0003895")
                    p.click("#filter button")
                    p.locator("#results .result").first.click()
                    p.wait_for_selector("#results .primary")
                    snap("explorer")
                    p.click("#results .primary")
                    p.wait_for_selector(".timeline")
                else:
                    p.fill("#term", "depreciation")
                    p.select_option("#category", "v5")
                    p.locator("#results summary").first.click()
                    snap("library")
                    p.locator("#results details button").first.click()
                    p.wait_for_selector("article .chips")
            p.select_option(
                "#palette",
                (
                    "Light"
                    if p.evaluate("document.body.classList.contains('dark')")
                    else "Dark"
                ),
            )
            p.click("#demos")
            p.locator(".result").nth(2).click()
            p.wait_for_selector(".chips")
            assert "2,500" in p.inner_text("article")
            snap("cross-reference")
            p.click("#talk")
            snap("voice")
            p.click("#exit")
            p.click("#demos")
            p.locator(".result").nth(8).click()
            p.wait_for_selector("article:nth-of-type(2) .amount")
        p.close()
        print("Passed", width)
    browser.close()
