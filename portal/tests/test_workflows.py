from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, override_settings
from django.urls import resolve, reverse

from ..forms import ScoreForm
from ..models import AdminHOD, CustomUser, Staff, Students, TestScores
from ..services.imports import workbook_bytes, write_workbook
from . import PortalTestCase


@override_settings(CIE_SCORE_MAX=50, FINAL_SCORE_MAX=100)
class WorkflowTests(PortalTestCase):
    def test_invalid_scores_do_not_change_any_fields(self):
        client = self.login_as(self.teacher)
        for field, invalid in [
            ("test1", -1),
            ("test2", 51),
            ("test3", "nan"),
            ("attendance", 101),
            ("attendance", "inf"),
            ("test1", ""),
        ]:
            with self.subTest(field=field, value=invalid):
                payload = {"test1": 40, "test2": 40, "test3": 40, "attendance": 90}
                payload[field] = invalid
                client.post(reverse("edit_testscores", args=[self.score.pk]), payload)
                self.score.refresh_from_db()
                self.assertEqual(
                    (
                        self.score.test1,
                        self.score.test2,
                        self.score.test3,
                        self.score.attendance,
                    ),
                    (20, 25, 30, 90),
                )

    def test_score_limits_are_configurable(self):
        payload = {
            "test1": 75,
            "test2": 75,
            "test3": 75,
            "final": 90,
            "attendance": 100,
        }
        self.assertFalse(ScoreForm(payload).is_valid())
        with override_settings(CIE_SCORE_MAX=100):
            self.assertTrue(ScoreForm(payload).is_valid())
        payload["final"] = 101
        self.assertFalse(ScoreForm(payload).is_valid())

    def test_import_is_atomic_and_checks_permissions_and_values(self):
        client = self.login_as(self.teacher)
        valid = {
            "subject_code": "CS101",
            "usn": "other_student",
            "test1": 40,
            "test2": 40,
            "test3": 40,
            "final": 80,
            "attendance": 90,
        }
        for invalid in [
            dict(valid, subject_code="CS102"),
            dict(valid, test1=51),
            dict(valid, final=None),
            dict(valid, attendance=-1),
        ]:
            upload = SimpleUploadedFile("marks.xlsx", workbook_bytes([valid, invalid]))
            client.post("/excel_dump_view", {"file": upload})
            self.assertEqual(TestScores.objects.count(), 2)
        client.post(
            "/excel_dump_view",
            {"file": SimpleUploadedFile("marks.xlsx", workbook_bytes([valid]))},
        )
        self.assertEqual(TestScores.objects.count(), 3)

    def test_navigation_destinations_resolve_and_load_for_each_role(self):
        from html.parser import HTMLParser

        class Links(HTMLParser):
            def __init__(self):
                super().__init__()
                self.links = []

            def handle_starttag(self, tag, attrs):
                if tag == "a":
                    self.links.append(dict(attrs).get("href", ""))

        for user, home in [
            (self.admin, "/hod_profile"),
            (self.teacher, "/staff_profile"),
            (self.student, "/student_profile"),
        ]:
            client = self.login_as(user)
            response = client.get(home)
            self.assertEqual(response.status_code, 200)
            parser = Links()
            parser.feed(response.content.decode())
            self.assertNotIn("", parser.links)
            self.assertNotIn("Notifications", response.content.decode())
            for link in set(parser.links):
                if link.startswith("/"):
                    with self.subTest(user=user.username, link=link):
                        resolve(link)
                        self.assertEqual(client.get(link, follow=True).status_code, 200)

    def test_real_excel_upload_and_student_result_visibility(self):
        client = self.login_as(self.teacher)
        workbook = BytesIO()
        write_workbook(
            workbook,
            [
                {
                    "subject_code": "CS101",
                    "usn": "other_student",
                    "test1": 45,
                    "test2": 42,
                    "test3": 40,
                    "final": 85,
                    "attendance": 92,
                }
            ],
            sheet_name="Sheet1",
        )
        response = client.post(
            "/excel_dump_view",
            {"file": SimpleUploadedFile("marks.xlsx", workbook.getvalue())},
        )
        self.assertEqual(response.status_code, 302)
        score = TestScores.objects.get(
            subject_code=self.subject, usn=self.other_student
        )
        self.assertEqual(score.test1, 45)
        student_client = self.login_as(self.other_student)
        response = student_client.get("/student_view_results")
        self.assertEqual(list(response.context["test_scores"]), [score])

    def test_admin_confirmation_pages_and_deletion_redirects(self):
        client = self.login_as(self.admin)
        for role, model, prefix in [
            ("2", Staff, "staff"),
            ("3", Students, "student"),
            ("1", AdminHOD, "admin"),
        ]:
            user = self.user("disposable_" + prefix, role)
            if model is Students:
                profile = model.objects.create(
                    admin=user,
                    course_id=self.course,
                    session_year_id=self.year,
                    gender="Demo",
                    address="Demo",
                )
            else:
                profile = model.objects.create(admin=user, department=self.course)
            name = (
                "delete_admin_hod_confirm"
                if prefix == "admin"
                else "delete_" + prefix + "_confirm"
            )
            self.assertEqual(client.get(reverse(name, args=[user.pk])).status_code, 200)
            response = client.post(
                "/delete_" + prefix, {prefix + "_id": profile.pk}, follow=True
            )
            self.assertEqual(response.status_code, 200)
            self.assertFalse(CustomUser.objects.filter(pk=user.pk).exists())

    def test_populated_management_links_resolve(self):
        from html.parser import HTMLParser

        class Links(HTMLParser):
            def __init__(self):
                super().__init__()
                self.links = []

            def handle_starttag(self, tag, attrs):
                href = dict(attrs).get("href", "")
                if tag == "a" and href.startswith("/"):
                    self.links.append(href)

        cases = [
            (self.admin, "/manage_admin", {}),
            (self.admin, "/manage_course", {}),
            (self.admin, "/manage_session", {}),
            (self.admin, "/manage_staff", {"department": "Engineering"}),
            (self.admin, "/manage_students", {"department": "Engineering"}),
            (
                self.teacher,
                "/staff_manage_testscore",
                {"department": "Engineering", "subject_code": "CS101"},
            ),
            (
                self.teacher,
                "/staff_view_test_details",
                {"department": "Engineering", "semester": 1},
            ),
        ]
        for user, page, payload in cases:
            client = self.login_as(user)
            response = client.post(page, payload) if payload else client.get(page)
            self.assertEqual(response.status_code, 200)
            parser = Links()
            parser.feed(response.content.decode())
            for href in set(parser.links):
                with self.subTest(page=page, href=href):
                    resolve(href)
                    self.assertEqual(client.get(href, follow=True).status_code, 200)

    def test_workbook_rejects_bad_headers_limits_and_malformed_xml(self):
        from zipfile import ZipFile

        from django.core.exceptions import ValidationError
        from openpyxl import Workbook

        from ..services.imports import read_workbook

        variants = [b"not an xlsx", workbook_bytes([{"wrong": "header"}])]
        workbook = Workbook()
        workbook.active.append(["name", "name"])
        output = BytesIO()
        workbook.save(output)
        variants.append(output.getvalue())
        variants.append(workbook_bytes([{"name": index} for index in range(1001)]))
        original = BytesIO(workbook_bytes([{"name": "value"}]))
        corrupt = BytesIO()
        with ZipFile(original) as source, ZipFile(corrupt, "w") as target:
            for name in source.namelist():
                target.writestr(
                    name,
                    b"<broken" if name == "[Content_Types].xml" else source.read(name),
                )
        variants.append(corrupt.getvalue())
        for content in variants:
            with self.subTest(size=len(content)), self.assertRaises(ValidationError):
                read_workbook(SimpleUploadedFile("records.xlsx", content), ("name",))

    def test_migration_history_and_deferred_screens_are_preserved(self):
        import hashlib
        import json
        from pathlib import Path

        from django.conf import settings

        root = Path(settings.BASE_DIR)
        manifest = json.loads((root / "docs/migration_manifest.json").read_text())
        actual = {
            p.name: hashlib.sha256(
                p.read_text(encoding="utf-8").replace("\r\n", "\n").encode()
            ).hexdigest()
            for p in (root / "portal/migrations").glob("*.py")
            if p.name != "__init__.py"
        }
        self.assertEqual(actual, manifest)
        for name in (
            "attendance/staff_take_attendance.html",
            "attendance/staff_update_attendance.html",
            "notifications/notification_template.html",
        ):
            self.assertTrue((root / "portal/templates/portal" / name).is_file())


class DeploymentConfigurationTests(SimpleTestCase):
    def load_configuration(self, **values):
        import os
        import types
        from pathlib import Path
        from unittest.mock import patch

        from django.conf import settings

        path = Path(settings.BASE_DIR) / "config/settings.py"
        keys = {
            "RNS_ENV",
            "DATABASE_URL",
            "RNS_DEMO_DATABASE",
            "RENDER",
            "RENDER_EXTERNAL_HOSTNAME",
            "SECRET_KEY",
            "RNS_SECRET_KEY",
            "DJANGO_ALLOWED_HOSTS",
        }
        environment = {
            key: value for key, value in os.environ.items() if key not in keys
        }
        module = types.ModuleType("isolated_deployment_settings")
        module.__file__ = str(path)
        with patch.dict(os.environ, {**environment, **values}, clear=True):
            exec(
                compile(path.read_text(encoding="utf-8"), str(path), "exec"),
                module.__dict__,
            )
        return module

    def test_local_database_and_demo_defaults_remain_available(self):
        config = self.load_configuration()
        self.assertTrue(config.DEBUG)
        self.assertTrue(config.DEMO_MODE)
        self.assertEqual(
            config.DATABASES["default"]["ENGINE"], "django.db.backends.sqlite3"
        )

    def test_render_preserves_postgres_url_and_accepts_external_host(self):
        config = self.load_configuration(
            RENDER="true",
            RENDER_EXTERNAL_HOSTNAME="college.example.com",
            SECRET_KEY="test-only-key",
            DATABASE_URL="postgresql://audit:unused@localhost/existing?sslmode=require",
        )
        self.assertFalse(config.DEBUG)
        self.assertFalse(config.DEMO_MODE)
        self.assertIn("college.example.com", config.ALLOWED_HOSTS)
        self.assertNotIn("*", config.ALLOWED_HOSTS)
        self.assertEqual(config.CSRF_TRUSTED_ORIGINS, ["https://college.example.com"])
        self.assertEqual(
            config.SECURE_PROXY_SSL_HEADER, ("HTTP_X_FORWARDED_PROTO", "https")
        )
        self.assertTrue(config.SESSION_COOKIE_SECURE and config.CSRF_COOKIE_SECURE)
        database = config.DATABASES["default"]
        self.assertEqual(database["ENGINE"], "django.db.backends.postgresql")
        self.assertEqual(database["NAME"], "existing")
        self.assertEqual(database["OPTIONS"]["sslmode"], "require")
        from django.db.backends.postgresql.base import Database

        self.assertTrue(hasattr(Database, "connect"))

    def test_mysql_backend_remains_loadable_without_connecting(self):
        config = self.load_configuration(
            DATABASE_URL="mysql://audit:unused@localhost/existing"
        )
        self.assertEqual(
            config.DATABASES["default"]["ENGINE"], "django.db.backends.mysql"
        )
        from django.db.backends.mysql.base import Database

        self.assertTrue(hasattr(Database, "connect"))
        self.assertFalse(config.DEMO_MODE)

    def test_render_refuses_shared_demo_secret(self):
        from django.core.exceptions import ImproperlyConfigured

        with self.assertRaisesMessage(ImproperlyConfigured, "SECRET_KEY"):
            self.load_configuration(
                RENDER="true",
                DATABASE_URL="postgresql://audit:unused@localhost/existing",
            )

    def test_render_refuses_silent_sqlite_fallback(self):
        from django.core.exceptions import ImproperlyConfigured

        with self.assertRaisesMessage(ImproperlyConfigured, "DATABASE_URL"):
            self.load_configuration(RENDER="true", SECRET_KEY="test-only-key")

    def test_explicit_local_database_overrides_ambient_hosted_url(self):
        config = self.load_configuration(
            DATABASE_URL="postgresql://audit:unused@localhost/existing",
            RNS_DEMO_DATABASE="explicit.sqlite3",
        )
        self.assertEqual(
            config.DATABASES["default"]["ENGINE"], "django.db.backends.sqlite3"
        )
        self.assertTrue(config.DEMO_MODE)

    @override_settings(DEBUG=False, WHITENOISE_USE_FINDERS=True)
    def test_static_css_is_served_without_development_server(self):
        response = self.client.get("/static/portal/css/portal.css")
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/css", response["Content-Type"])
        self.assertIn(b"@font-face", b"".join(response.streaming_content))

    def test_container_production_uses_hosted_configuration(self):
        config = self.load_configuration(
            RNS_ENV="production",
            SECRET_KEY="test-only-key",
            DATABASE_URL="postgresql://audit:unused@localhost/existing",
            DJANGO_ALLOWED_HOSTS="college.example.com",
        )
        self.assertTrue(config.HOSTED)
        self.assertFalse(config.DEBUG)
        self.assertFalse(config.DEMO_MODE)
        self.assertIn("college.example.com", config.ALLOWED_HOSTS)

    def test_neon_pooler_disables_transaction_incompatible_cursors(self):
        config = self.load_configuration(
            DATABASE_URL="postgresql://audit:unused@ep-demo-pooler.c-6.ap-southeast-1.aws.neon.tech/existing"
        )
        self.assertTrue(config.DATABASES["default"]["DISABLE_SERVER_SIDE_CURSORS"])
