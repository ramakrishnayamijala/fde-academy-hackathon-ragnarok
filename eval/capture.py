"""Optional. Run after installing Playwright with the local app active."""
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright
url=sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:8000/'
Path('screenshots').mkdir(exist_ok=True)
with sync_playwright() as w:
    browser=w.chromium.launch(channel='msedge' if sys.platform=='win32' else 'chromium')
    page=browser.new_page(viewport={'width':1350,'height':990})
    page.goto(url)
    for i,name in [(1,'calculation'),(2,'authority'),(3,'field'),(5,'privacy')]:
        page.locator('aside button').nth(i).click()
        page.wait_for_selector('#result',timeout=6000)
        print(page.locator('#body').inner_text())
        page.screenshot(path='screenshots/'+name+'.png',full_page=True)
    browser.close()
