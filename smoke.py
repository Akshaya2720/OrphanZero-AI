"""Optional browser check on a FRESH test database only."""

import os, secrets
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(
        executable_path=os.getenv("CHROMIUM"),
        args=["--no-sandbox", "--enable-unsafe-swiftshader"],
    )
    p = browser.new_page()
    p.set_default_timeout(6000)
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.goto("http://127.0.0.1:8112")

    def click(t):
        p.get_by_text(t, exact=True).first.click()

    click("Launch workspace")
    p.get_by_text("Create local administrator").wait_for()
    p.fill("[name=name]", "testadmin")
    p.fill("[name=password]", secrets.token_hex(16))
    click("Create account")
    click("Load synthetic set")
    p.locator("circle[role=button]").first.wait_for()
    click("Image archive")
    p.wait_for_function("document.querySelector('.frame img')?.naturalWidth>0")
    click("ZeroLabel")
    click("PhenoTwin")
    click("Compare")
    p.locator(".frame").nth(1).wait_for()
    click("Discovery lab")
    click("Blind experiment")
    click("Run blind experiment")
    p.get_by_text("AUROC", exact=True).wait_for()
    p.set_viewport_size(dict(width=390, height=844))
    assert p.evaluate("document.body.scrollWidth<=390")
    click("Administration")
    click("Check Orthanc")
    p.get_by_text("Orthanc unavailable", exact=False).wait_for()
    assert not errors, errors
    print("Browser smoke passed")
