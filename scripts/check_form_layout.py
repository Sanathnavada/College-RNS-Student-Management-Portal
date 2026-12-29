import os
import re
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "var" / "screenshots"
OUT.mkdir(parents=True, exist_ok=True)
BASE = os.environ.get("RNS_BASE_URL", "http://127.0.0.1:8000").rstrip("/")

with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page(viewport={"width": 1440, "height": 1000})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(BASE, wait_until="networkidle")
    assert not re.search(
        r"\bR\s*N\s*S(?:IT)?\b", page.locator("body").inner_text(), re.I
    )
    assert page.locator(".rns-login-brand img").count() == 1
    page.screenshot(
        path=str(OUT / "login-desktop.png"), full_page=True, animations="disabled"
    )
    cases = {
        "admin": [
            "/add_student",
            "/add_staff",
            "/add_admin",
            "/hod_edit_profile",
            "/add_course",
            "/add_session",
        ],
        "staff": [
            "/staff_edit_profile",
            "/add_results",
            "/staff_apply_leave",
            "/staff_feedback",
        ],
        "student": [
            "/student_edit_profile",
            "/student_apply_leave",
            "/student_feedback",
        ],
    }
    for role, paths in cases.items():
        page.goto(BASE)
        page.locator("#email").fill(role + "@rns.local")
        page.locator("#password").fill("RnsDemo123!")
        page.get_by_role("button", name="Sign in", exact=True).click()
        page.wait_for_url(BASE + "/home/")
        for path in paths:
            page.set_viewport_size({"width": 1440, "height": 1000})
            response = page.goto(BASE + path, wait_until="networkidle")
            assert response.status == 200, path
            card = page.locator(".compact-form-card").first
            assert card.bounding_box()["width"] <= 961, path
            assert page.evaluate(
                "document.documentElement.scrollWidth <= innerWidth"
            ), path
            if path in ["/add_student", "/add_staff", "/add_results"]:
                assert page.locator("#entry-panel").is_visible()
                assert page.locator("#import-panel").is_hidden()
                entry_height = card.bounding_box()["height"]
                if path == "/add_results":
                    dates = [
                        page.locator("[name=" + name + "]").bounding_box()
                        for name in ["test1_date", "test2_date", "test3_date"]
                    ]
                    assert (
                        max(box["y"] for box in dates) - min(box["y"] for box in dates)
                        < 2
                    )
                    assert entry_height < 450, entry_height
                page.locator("#import-tab").click()
                assert page.locator("#entry-panel").is_hidden()
                assert page.locator("#import-panel").is_visible()
                assert page.locator("#import-panel input[type=file]").count() == 1
                page.screenshot(
                    path=str(OUT / (role + path.replace("/", "-") + "-import.png")),
                    full_page=True,
                    animations="disabled",
                )
                page.locator("#import-tab").press("ArrowLeft")
                assert page.locator("#entry-panel").is_visible()
                page.reload(wait_until="networkidle")
                assert page.locator("#entry-panel").is_visible()
            if path == "/staff_edit_profile":
                assert card.bounding_box()["height"] < 650, card.bounding_box()[
                    "height"
                ]
            page.screenshot(
                path=str(OUT / (role + path.replace("/", "-") + "-compact.png")),
                full_page=True,
                animations="disabled",
            )
            page.set_viewport_size({"width": 390, "height": 844})
            page.screenshot(
                path=str(OUT / (role + path.replace("/", "-") + "-compact-mobile.png")),
                full_page=True,
                animations="disabled",
            )
            assert page.evaluate(
                "document.documentElement.scrollWidth <= innerWidth"
            ), path + " mobile"
            grids = page.locator(".form-grid:visible")
            if grids.count():
                assert (
                    grids.first.evaluate(
                        '(element) => getComputedStyle(element).gridTemplateColumns.split(" ").length'
                    )
                    == 1
                )
        page.set_viewport_size({"width": 1440, "height": 1000})
        page.get_by_role("button", name="Sign out").click()
        page.wait_for_url(BASE + "/")
        print(
            role + ": compact forms, responsive layouts and import switching verified"
        )
    assert not errors, errors
    browser.close()
