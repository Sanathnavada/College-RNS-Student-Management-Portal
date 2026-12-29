"""Exercise a synthetic demo over real browser/HTTPS; remove owned test records."""

import argparse
import uuid
from io import BytesIO

from openpyxl import Workbook
from playwright.sync_api import expect, sync_playwright


def workbook(record):
    book = Workbook()
    book.active.title = "Sheet1"
    book.active.append(list(record))
    book.active.append(list(record.values()))
    output = BytesIO()
    book.save(output)
    book.close()
    return {
        "name": "smoke.xlsx",
        "mimeType": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "buffer": output.getvalue(),
    }


def run(base):
    base = base.rstrip("/")
    tag = uuid.uuid4().hex[:8]
    username = "SMK" + tag
    email = "smoke-" + tag + "@rns-demo.test"
    password = "RnsDemo123!"
    owned = []
    errors = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome", headless=True)

        def login(address, key=password):
            context = browser.new_context(viewport={"width": 1440, "height": 1000})
            page = context.new_page()
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on(
                "response",
                lambda response: (
                    errors.append(f"HTTP {response.status}: {response.url}")
                    if response.status >= 500
                    else None
                ),
            )
            page.on("dialog", lambda dialog: dialog.accept())
            page.goto(base + "/", wait_until="networkidle")
            page.locator("#email").fill(address)
            page.locator("#password").fill(key)
            page.get_by_role("button", name="Sign in", exact=True).click()
            page.wait_for_url(base + "/home/")
            return page

        def goto(page, path):
            response = page.goto(base + path, wait_until="networkidle")
            assert response.status == 200, path

        def own_row(page, text):
            row = page.locator("tr").filter(has_text=text)
            expect(row).to_have_count(1)
            href = row.get_by_role("link", name="Edit", exact=True).get_attribute(
                "href"
            )
            owned.append(href.replace("/edit/", "/delete/"))
            return row

        admin = login("admin@rns.local")
        try:
            goto(admin, "/students/new/")
            for name, value in {
                "first_name": "Smoke",
                "last_name": tag,
                "username": username,
                "email": email,
                "password": password,
                "section": "A",
                "gender": "F",
                "address": "Synthetic browser verification",
            }.items():
                admin.locator(f"[name={name}]").fill(value)
            admin.locator("[name=course_id]").select_option(label="Computer Science")
            department = admin.locator("[name=course_id]").input_value()
            year = admin.locator("[name=session_year_id] option").evaluate_all(
                "options => options.find(option => option.value).value"
            )
            admin.locator("[name=session_year_id]").select_option(year)
            admin.get_by_role("button", name="Add student", exact=True).click()
            admin.wait_for_url(base + "/students/")
            row = own_row(admin, username)
            row.get_by_role("link", name="Edit", exact=True).click()
            admin.locator("[name=address]").fill(
                "Updated synthetic browser verification"
            )
            admin.get_by_role("button", name="Save changes", exact=True).click()
            expect(admin.locator("tr").filter(has_text=username)).to_contain_text(
                "Updated synthetic"
            )
            print("PASS: administrator creates and edits student", flush=True)

            record = {
                "email": "import-" + email,
                "password": password,
                "first_name": "Import",
                "last_name": tag,
                "username": username + "I",
                "address": "Synthetic import",
                "course_id": int(department),
                "session_year_id_id": int(year),
                "section": "A",
                "gender": "F",
                "father_name": "",
                "father_num": 0,
                "mother_name": "",
                "mother_num": 0,
                "gaurdian_name": "",
                "gaurdian_num": "",
                "parent_or_gaurdian_email": "",
            }
            goto(admin, "/students/new/")
            admin.locator("#import-tab").click()
            admin.locator("#import-workbook").set_input_files(workbook(record))
            admin.get_by_role("button", name="Import workbook", exact=True).click()
            expect(
                admin.get_by_text("Imported 1 accounts.", exact=True)
            ).to_be_visible()
            goto(admin, "/students/")
            own_row(admin, username + "I")

            goto(admin, "/faculty/new/")
            admin.locator("#import-tab").click()
            admin.locator("#import-workbook").set_input_files(
                workbook(
                    {
                        "first_name": "Faculty",
                        "last_name": tag,
                        "username": username + "F",
                        "email": "faculty-" + email,
                        "password": password,
                        "department_id": int(department),
                        "gender": "F",
                        "address": "Synthetic faculty import",
                    }
                )
            )
            admin.get_by_role("button", name="Import workbook", exact=True).click()
            expect(
                admin.get_by_text("Imported 1 accounts.", exact=True)
            ).to_be_visible()
            goto(admin, "/faculty/")
            own_row(admin, username + "F")
            print("PASS: student and faculty XLSX imports", flush=True)

            goto(admin, "/departments/new/")
            admin.locator("[name=course_name]").fill("Smoke " + tag)
            admin.locator("form.structured-form button[type=submit]").click()
            row = own_row(admin, "Smoke " + tag)
            row.get_by_role("link", name="Edit", exact=True).click()
            admin.locator("[name=course_name]").fill("Updated Smoke " + tag)
            admin.locator("form.structured-form button[type=submit]").click()
            expect(
                admin.get_by_text("Updated Smoke " + tag, exact=True)
            ).to_be_visible()
            print("PASS: department create/edit", flush=True)

            for resource, suffix, label in [
                ("faculty", "M", "faculty"),
                ("administrators", "A", "administrator"),
            ]:
                goto(admin, f"/{resource}/new/")
                if admin.locator("#entry-tab").count():
                    admin.locator("#entry-tab").click()
                for name, value in {
                    "first_name": "Manual",
                    "last_name": tag,
                    "username": username + suffix,
                    "email": suffix + "-" + email,
                    "password": password,
                    "gender": "F",
                    "address": "Synthetic manual entry",
                }.items():
                    admin.locator(f"[name={name}]").fill(value)
                admin.locator("[name=department]").select_option(department)
                admin.get_by_role("button", name="Add " + label, exact=True).click()
                admin.wait_for_url(base + f"/{resource}/")
                own_row(admin, username + suffix)
            goto(admin, "/academic-years/")
            before = set(
                admin.locator('a[href*="/edit/"]').evaluate_all(
                    "links=>links.map(link=>link.getAttribute('href'))"
                )
            )
            goto(admin, "/academic-years/new/")
            admin.locator("[name=session_start_year]").fill("2029-08-01")
            admin.locator("[name=session_end_year]").fill("2030-07-31")
            admin.locator("form.structured-form button[type=submit]").click()
            admin.wait_for_url(base + "/academic-years/")
            after = set(
                admin.locator('a[href*="/edit/"]').evaluate_all(
                    "links=>links.map(link=>link.getAttribute('href'))"
                )
            )
            created = after - before
            assert len(created) == 1
            edit_year = created.pop()
            owned.append(edit_year.replace("/edit/", "/delete/"))
            goto(admin, edit_year)
            admin.locator("[name=session_end_year]").fill("2030-08-01")
            admin.locator("form.structured-form button[type=submit]").click()
            admin.wait_for_url(base + "/academic-years/")
            subject_code = "S" + tag
            goto(admin, "/subjects/new/")
            admin.locator("[name=subject_name]").fill("Smoke subject " + tag)
            admin.locator("[name=subject_code]").fill(subject_code)
            admin.locator("[name=course_id]").select_option(department)
            admin.locator("[name=staff_id]").select_option(label="demo_staff")
            admin.locator("[name=sem]").fill("3")
            admin.locator("form.structured-form button[type=submit]").click()
            admin.wait_for_url(base + "/subjects/")
            row = own_row(admin, subject_code)
            row.get_by_role("link", name="Edit", exact=True).click()
            admin.locator("[name=subject_name]").fill("Updated subject " + tag)
            admin.locator("form.structured-form button[type=submit]").click()
            admin.wait_for_url(base + "/subjects/")
            print(
                "PASS: manual faculty/admin creation, academic-year create/edit, subject create/edit",
                flush=True,
            )

            faculty = login("staff@rns.local")
            goto(faculty, "/assessments/new/")
            faculty.locator("#import-tab").click()
            faculty.locator("#import-workbook").set_input_files(
                workbook(
                    {
                        "subject_code": "DEMO-CS301",
                        "usn": username,
                        "test1": 42,
                        "test2": 43,
                        "test3": 44,
                        "final": 84,
                        "attendance": 96,
                    }
                )
            )
            faculty.get_by_role("button", name="Import workbook", exact=True).click()
            expect(
                faculty.get_by_text("Imported 1 result records.", exact=True)
            ).to_be_visible()
            goto(faculty, "/assessments/results/")
            faculty.locator("tr").filter(has_text=username).get_by_role(
                "link", name="Edit", exact=True
            ).click()
            faculty.locator("[name=test1]").fill("43.5")
            faculty.get_by_role("button", name="Save", exact=True).click()
            expect(
                faculty.get_by_text("Scores updated successfully.", exact=True)
            ).to_be_visible()
            goto(faculty, "/assessments/new/")
            faculty.locator("#entry-tab").click()
            faculty.locator("[name=subject_code]").select_option(subject_code)
            faculty.locator("[name=semester]").select_option("3")
            for name, value in {
                "test1_date": "2027-02-01",
                "test2_date": "2027-02-15",
                "test3_date": "2027-03-01",
            }.items():
                faculty.locator(f"[name={name}]").fill(value)
            faculty.get_by_role("button", name="Add Test Details", exact=True).click()
            expect(
                faculty.get_by_text("Assessment schedule saved.", exact=True)
            ).to_be_visible()
            goto(faculty, "/assessments/schedule/")
            faculty.locator("tr").filter(has_text=subject_code).get_by_role(
                "link", name="Edit", exact=True
            ).click()
            faculty.locator("[name=test2_date]").fill("2027-02-20")
            faculty.get_by_role("button", name="Save", exact=True).click()
            expect(
                faculty.get_by_text("Assessment schedule updated.", exact=True)
            ).to_be_visible()
            print("PASS: assigned assessment schedule create/edit", flush=True)
            student = login(email)
            goto(student, "/my/results/")
            expect(student.locator("tr").filter(has_text="DEMO-CS301")).to_contain_text(
                "43.5"
            )
            goto(student, "/my/schedule/")
            expect(student.get_by_text(subject_code, exact=True)).to_be_visible()
            goto(student, "/profile/edit/")
            student.locator("[name=first_name]").fill("Smoke Updated")
            student.locator("[name=password]").fill("RnsSmokeChanged!123")
            student.get_by_role("button", name="Save changes", exact=True).click()
            student.wait_for_url(base + "/home/")
            student = login(email, "RnsSmokeChanged!123")
            goto(student, "/profile/edit/")
            student.locator("[name=password]").fill(password)
            student.get_by_role("button", name="Save changes", exact=True).click()
            student.wait_for_url(base + "/home/")
            student = login(email)
            print(
                "PASS: student schedule visibility and profile/password/session round trip",
                flush=True,
            )
            assert student.request.get(base + "/students/").status == 403
            assert faculty.request.get(base + "/administrators/").status == 403
            print(
                "PASS: faculty imports/edits marks; student sees result; role boundaries hold",
                flush=True,
            )

            faculty_requests = login("faculty-" + email)
            for person, group, reason_field in [
                (student, "students", "leave_msg"),
                (faculty_requests, "faculty", "leave_message"),
            ]:
                leave = "Smoke leave " + group + " " + tag
                feedback = "Smoke feedback " + group + " " + tag
                reply = "Smoke reply " + group + " " + tag
                goto(person, f"/leave/{group}/apply/")
                person.locator("[name=leave_date]").fill("2027-03-01")
                person.locator(f"[name={reason_field}]").fill(leave)
                person.get_by_role("button", name="Apply for Leave", exact=True).click()
                expect(person.locator("tr").filter(has_text=leave)).to_contain_text(
                    "Pending"
                )
                goto(admin, f"/leave/{group}/")
                admin.locator("tr").filter(has_text=leave).get_by_role(
                    "button", name="Approve", exact=True
                ).click()
                goto(person, f"/leave/{group}/apply/")
                expect(person.locator("tr").filter(has_text=leave)).to_contain_text(
                    "Approved"
                )
                rejected = leave + " declined"
                goto(person, f"/leave/{group}/apply/")
                person.locator("[name=leave_date]").fill("2027-03-02")
                person.locator(f"[name={reason_field}]").fill(rejected)
                person.get_by_role("button", name="Apply for Leave", exact=True).click()
                goto(admin, f"/leave/{group}/")
                admin.locator("tr").filter(has_text=rejected).get_by_role(
                    "button", name="Disapprove", exact=True
                ).click()
                goto(person, f"/leave/{group}/apply/")
                expect(person.locator("tr").filter(has_text=rejected)).to_contain_text(
                    "Rejected"
                )
                goto(person, f"/feedback/{group}/submit/")
                person.locator("[name=feedback_msg]").fill(feedback)
                person.get_by_role(
                    "button", name="Leave a Feedback Message", exact=True
                ).click()
                goto(admin, f"/feedback/{group}/")
                admin.locator("tr").filter(has_text=feedback).get_by_role(
                    "button", name="Reply", exact=True
                ).click()
                admin.locator("#reply_message").fill(reply)
                admin.locator("#reply_btn").click()
                expect(admin.locator("tr").filter(has_text=feedback)).to_contain_text(
                    reply
                )
                goto(person, f"/feedback/{group}/submit/")
                expect(person.locator("tr").filter(has_text=feedback)).to_contain_text(
                    reply
                )
                print(
                    "PASS: "
                    + group
                    + " leave approval/rejection and feedback AJAX reply",
                    flush=True,
                )
            assert not errors, errors
        finally:
            for path in reversed(owned):
                goto(admin, path)
                admin.get_by_role("button", name="Delete record", exact=True).click()
                admin.wait_for_url(lambda url: not url.endswith("/delete/"))
            browser.close()
        print(
            "PASS: owned test accounts/records deleted; no JavaScript/server errors",
            flush=True,
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument(
        "--exercise-demo",
        action="store_true",
        required=True,
        help="Explicitly allow writes to an authorized synthetic demo",
    )
    args = parser.parse_args()
    run(args.url)
