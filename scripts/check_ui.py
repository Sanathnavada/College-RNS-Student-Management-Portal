import os
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "var" / "screenshots"
OUT.mkdir(parents=True, exist_ok=True)
base = os.environ.get("RNS_BASE_URL", "http://127.0.0.1:8000").rstrip("/")

with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page(
        viewport={"width": 1440, "height": 1000}, device_scale_factor=1
    )
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(base, wait_until="networkidle")
    assert "RNSIT" in page.title()
    page.evaluate("document.fonts.ready")
    assert page.evaluate("document.fonts.check('16px Source Sans Pro')")
    assert (
        page.locator(".login-submit").evaluate(
            "(element) => getComputedStyle(element).backgroundColor"
        )
        == "rgb(255, 101, 0)"
    )
    assert page.locator(".rns-login-brand img").evaluate(
        "(image) => image.complete && image.naturalWidth > 0"
    )
    assert page.locator(".rns-campus-main").evaluate(
        "(image) => image.complete && image.naturalWidth > 0"
    )
    page.screenshot(
        path=str(OUT / "login-desktop.png"), full_page=True, animations="disabled"
    )
    page.locator("#password").fill("test")
    page.get_by_role("button", name="Show password").click()
    assert page.locator("#password").get_attribute("type") == "text"
    page.get_by_role("button", name="Hide password").click()
    page.set_viewport_size({"width": 390, "height": 844})
    page.screenshot(
        path=str(OUT / "login-mobile.png"), full_page=True, animations="disabled"
    )
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (
        "Login overflows mobile viewport"
    )
    for role, home, form_path, table_path in [
        ("admin", "/admin_home", "/students/new/", "/departments/"),
        ("staff", "/staff_home", "/profile/edit/", "/assessments/schedule/"),
        ("student", "/student_home", "/profile/edit/", "/my/results/"),
    ]:
        page.set_viewport_size({"width": 1440, "height": 1000})
        page.goto(base)
        page.locator("#email").fill(role + "@rns.local")
        page.locator("#password").fill("RnsDemo123!")
        page.get_by_role("button", name="Sign in", exact=True).click()
        page.wait_for_url(base + "/home/")
        page.wait_for_load_state("networkidle")
        assert page.locator(".campus-nav-link.active").count() == 1
        assert (
            page.locator(".campus-sidebar").evaluate(
                "(element) => getComputedStyle(element).backgroundColor"
            )
            == "rgb(9, 1, 95)"
        )
        assert page.get_by_role("heading", name="My profile", exact=True).count() == 1
        assert "RNSIT" in page.title()
        assert page.locator(".rns-sidebar-logo").evaluate(
            "(image) => image.complete && image.naturalWidth > 0"
        )
        page.screenshot(
            path=str(OUT / (role + "-desktop.png")),
            full_page=True,
            animations="disabled",
        )
        page.set_viewport_size({"width": 390, "height": 844})
        page.screenshot(
            path=str(OUT / (role + "-mobile.png")),
            full_page=True,
            animations="disabled",
        )
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (
            role + " home overflows"
        )
        menu = page.locator(".menu-toggle")
        assert page.locator(".campus-sidebar").evaluate("(element) => element.inert")
        menu.click()
        assert menu.get_attribute("aria-expanded") == "true"
        assert not page.locator(".campus-sidebar").evaluate(
            "(element) => element.inert"
        )
        page.keyboard.press("Escape")
        assert menu.get_attribute("aria-expanded") == "false"
        page.goto(base + form_path, wait_until="networkidle")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (
            role + " form overflows"
        )
        page.screenshot(
            path=str(OUT / (role + "-form-mobile.png")),
            full_page=True,
            animations="disabled",
        )
        page.goto(base + table_path, wait_until="networkidle")
        if role == "student":
            assert page.get_by_text("DEMO-CS301", exact=True).count() == 1
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (
            role + " table overflows"
        )
        page.screenshot(
            path=str(OUT / (role + "-table-mobile.png")),
            full_page=True,
            animations="disabled",
        )
        page.set_viewport_size({"width": 1440, "height": 1000})
        page.goto(base + table_path, wait_until="networkidle")
        page.screenshot(
            path=str(OUT / (role + "-table-desktop.png")),
            full_page=True,
            animations="disabled",
        )
        if role == "admin":
            page.get_by_role("link", name="Delete", exact=True).first.click()
            page.on("dialog", lambda dialog: dialog.dismiss())
            before = page.url
            page.get_by_role("button", name="Delete record", exact=True).click()
            assert page.url == before
        page.get_by_role("button", name="Sign out", exact=False).click()
        page.wait_for_url(base + "/")
        print(role + ": desktop/mobile, login, navigation, forms and tables OK")
    assert not errors, errors
    print("No JavaScript page errors. Screenshots: " + str(OUT))
    browser.close()
