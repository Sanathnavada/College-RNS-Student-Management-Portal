from django.contrib.auth import authenticate
from django.test import override_settings
from django.urls import reverse

from ..forms import AccountForm
from ..models import (
    AdminHOD,
    Courses,
    CustomUser,
    SessionYearModel,
    Staff,
    StaffLeave,
    StudentLeave,
    Students,
    Subjects,
)
from ..services.people import save_person
from . import PortalTestCase


@override_settings(CIE_SCORE_MAX=50, FINAL_SCORE_MAX=100)
class PermissionTests(PortalTestCase):
    def test_active_login_and_inactive_account_rejection(self):
        self.assertEqual(
            authenticate(username=self.teacher.email, password="CollegeDemo123!"),
            self.teacher,
        )
        self.teacher.is_active = False
        self.teacher.save()
        self.assertIsNone(
            authenticate(username=self.teacher.email, password="CollegeDemo123!")
        )
        self.assertEqual(
            self.client.post(
                "/doLogin", {"email": self.teacher.email, "password": "CollegeDemo123!"}
            ).url,
            "/",
        )

    def test_ambiguous_or_missing_email_fails_cleanly(self):
        duplicate = self.user("duplicate", "2")
        duplicate.email = self.teacher.email
        duplicate.save()
        self.assertIsNone(
            authenticate(username=self.teacher.email, password="CollegeDemo123!")
        )
        self.assertIsNone(authenticate(username="", password="CollegeDemo123!"))

    def test_account_operation_hashes_password_and_keeps_blank_password(self):
        values = {
            "username": self.student.username,
            "email": self.student.email,
            "password": "ChangedPassword123!",
            "first_name": "Updated",
        }
        user, _ = save_person(values, role="3", user=self.student)
        self.assertTrue(user.check_password("ChangedPassword123!"))
        encoded = user.password
        values["password"] = ""
        user, _ = save_person(values, role="3", user=user)
        self.assertEqual(user.password, encoded)
        self.assertNotIn(encoded, AccountForm(instance=user).as_p())

    def test_staff_can_edit_own_scores_but_not_another_subject(self):
        client = self.login_as(self.teacher)
        own = reverse("edit_testscores", args=[self.score.pk])
        other = reverse("edit_testscores", args=[self.other_score.pk])
        self.assertEqual(client.get(own).status_code, 200)
        self.assertEqual(client.get(other).status_code, 404)
        self.assertEqual(
            client.post(
                other, {"test1": 40, "test2": 40, "test3": 40, "attendance": 95}
            ).status_code,
            404,
        )
        self.assertEqual(
            client.post(
                own, {"test1": 40.5, "test2": 40, "test3": 40, "attendance": 95}
            ).status_code,
            302,
        )
        self.score.refresh_from_db()
        self.other_score.refresh_from_db()
        self.assertEqual(self.score.test1, 40.5)
        self.assertEqual(self.other_score.test1, 20)

    def test_staff_lists_only_assigned_subjects_and_scores(self):
        client = self.login_as(self.teacher)
        self.assertEqual(
            list(client.get("/add_results").context["subjects"]), [self.subject]
        )
        self.assertEqual(
            list(client.get("/filter_for_edit_results").context["subcodes"]),
            [self.subject],
        )
        response = client.post(
            "/staff_manage_testscore",
            {
                "department": "Engineering",
                "subject_code": self.other_subject.subject_code,
            },
        )
        self.assertEqual(list(response.context["tests"]), [])

    def test_staff_cannot_edit_or_reassign_another_teachers_schedule(self):
        client = self.login_as(self.teacher)
        self.assertEqual(
            client.get(
                reverse("edit_testdetails", args=[self.other_details.pk])
            ).status_code,
            404,
        )
        response = client.post(
            reverse("edit_testdetails", args=[self.details.pk]),
            {
                "subject_code": self.other_subject.subject_code,
                "semester": 1,
                "test1_date": "2026-09-01",
                "test2_date": "2026-10-01",
                "test3_date": "2026-11-01",
            },
        )
        self.assertEqual(response.status_code, 404)
        response = client.post(
            "/add_testdetails_form_save",
            {"subject_code": self.other_subject.subject_code},
        )
        self.assertEqual(response.status_code, 404)

    def test_admin_approvals_require_post_and_csrf(self):
        student_profile = Students.objects.get(admin=self.student)
        staff_profile = Staff.objects.get(admin=self.teacher)
        for model, relation, profile, routes in [
            (
                StudentLeave,
                "student",
                student_profile,
                ["approve_student_leave", "disapprove_student_leave"],
            ),
            (
                StaffLeave,
                "staff_id",
                staff_profile,
                ["approve_staff_leave", "disapprove_staff_leave"],
            ),
        ]:
            for route in routes:
                leave = model.objects.create(
                    **{relation: profile},
                    leave_date="2026-12-28",
                    leave_message="Demo",
                    leave_status=0,
                )
                url = reverse(route, args=[leave.pk])
                client = self.login_as(self.admin, csrf=True)
                self.assertEqual(client.get(url).status_code, 405)
                self.assertEqual(client.post(url).status_code, 403)
                client.get("/student_leave_status")
                token = client.cookies["csrftoken"].value
                self.assertEqual(
                    client.post(url, {"csrfmiddlewaretoken": token}).status_code, 302
                )
                leave.refresh_from_db()
                self.assertEqual(
                    leave.leave_status, 2 if route.startswith("disapprove") else 1
                )

    def test_delete_requires_post_csrf_and_returns_to_existing_list(self):
        for route, model, payload, target in [
            (
                "/delete_course",
                Courses,
                {"course_id": self.course.pk},
                "/manage_course",
            ),
            (
                "/delete_staff",
                Staff,
                {"staff_id": Staff.objects.get(admin=self.other_teacher).pk},
                "/get_staff_list",
            ),
            (
                "/delete_student",
                Students,
                {"student_id": Students.objects.get(admin=self.other_student).pk},
                "/get_students_list",
            ),
            (
                "/delete_subject",
                Subjects,
                {"subject_id": self.other_subject.pk},
                "/get_subjects_list",
            ),
            (
                "/delete_session",
                SessionYearModel,
                {"session_id": self.year.pk},
                "/manage_session",
            ),
            (
                "/delete_admin",
                AdminHOD,
                {"admin_id": AdminHOD.objects.get(admin=self.admin).pk},
                "/manage_admin",
            ),
        ]:
            client = self.login_as(self.admin, csrf=True)
            self.assertEqual(client.get(route).status_code, 405)
            self.assertEqual(client.post(route, payload).status_code, 403)
        expendable = Courses.objects.create(course_name="Temporary")
        client.get("/add_course")
        token = client.cookies["csrftoken"].value
        response = client.post(
            "/delete_course", {"course_id": expendable.pk, "csrfmiddlewaretoken": token}
        )
        self.assertEqual(response.url, "/manage_course")
        self.assertFalse(Courses.objects.filter(pk=expendable.pk).exists())

    def test_admin_cannot_delete_own_account(self):
        client = self.login_as(self.admin)
        response = client.post(
            "/delete_admin", {"admin_id": AdminHOD.objects.get(admin=self.admin).pk}
        )
        self.assertEqual(response.url, "/manage_admin")
        self.assertTrue(CustomUser.objects.filter(pk=self.admin.pk).exists())

    def test_cross_role_access_is_forbidden(self):
        for user, url in [
            (self.student, "/add_results"),
            (self.teacher, "/student_leave_status"),
            (self.admin, "/add_results"),
        ]:
            self.assertEqual(self.login_as(user).get(url).status_code, 403)
        self.assertEqual(self.client.get("/add_results").status_code, 302)

    def test_student_profile_ignores_submitted_identity(self):
        client = self.login_as(self.student)
        response = client.post(
            "/student_edit_profile_save",
            {
                "student_id": self.other_student.pk,
                "username": "hijacked",
                "email": "changed@example.com",
                "first_name": "Updated",
                "last_name": "Student",
                "address": "Campus",
                "gender": "Demo",
                "father_num": 0,
                "mother_num": 0,
                "gaurdian_num": "",
            },
        )
        self.assertEqual(response.url, "/student_edit_profile")
        self.student.refresh_from_db()
        self.other_student.refresh_from_db()
        self.assertEqual(self.student.first_name, "Updated")
        self.assertEqual(self.student.email, "student@college.local")
        self.assertEqual(self.other_student.username, "other_student")

    def test_student_password_change_keeps_session(self):
        client = self.login_as(self.student)
        response = client.post(
            "/student_profile_save",
            {
                "first_name": "Student",
                "last_name": "Demo",
                "address": "Campus",
                "gender": "Demo",
                "father_num": 0,
                "mother_num": 0,
                "password": "ChangedCollege123!",
            },
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.student.refresh_from_db()
        self.assertTrue(self.student.check_password("ChangedCollege123!"))
        self.assertEqual(client.get("/student_profile").status_code, 200)

    def test_feedback_replies_require_csrf_and_still_work(self):
        from ..models import FeedbackStaff, FeedbackStudent

        for model, relation, profile, page, endpoint in [
            (
                FeedbackStudent,
                "student_id",
                Students.objects.get(admin=self.student),
                "/replyto_student_feedback",
                "/student_feedback_reply_msg",
            ),
            (
                FeedbackStaff,
                "staff_id",
                Staff.objects.get(admin=self.teacher),
                "/replyto_staff_feedback",
                "/staff_feedback_reply_msg",
            ),
        ]:
            feedback = model.objects.create(
                **{relation: profile}, feedback="Demo", feedback_reply=""
            )
            client = self.login_as(self.admin, csrf=True)
            self.assertEqual(
                client.post(
                    endpoint, {"id": feedback.pk, "message": "Reply"}
                ).status_code,
                403,
            )
            self.assertEqual(client.get(page).status_code, 200)
            response = client.post(
                endpoint,
                {
                    "id": feedback.pk,
                    "message": "Reply",
                    "csrfmiddlewaretoken": client.cookies["csrftoken"].value,
                },
            )
            self.assertEqual(response.content, b"True")
            feedback.refresh_from_db()
            self.assertEqual(feedback.feedback_reply, "Reply")

    def test_logout_requires_post_and_csrf(self):
        client = self.login_as(self.student, csrf=True)
        self.assertEqual(client.get("/logout_user").status_code, 405)
        self.assertEqual(client.post("/logout_user").status_code, 403)
        client.get("/student_profile")
        response = client.post(
            "/logout_user", {"csrfmiddlewaretoken": client.cookies["csrftoken"].value}
        )
        self.assertEqual(response.url, "/")
        self.assertNotIn("_auth_user_id", client.session)

    def test_student_leave_submission_and_admin_identity_display(self):
        client = self.login_as(self.student)
        client.post(
            "/student_apply_leave_save",
            {"leave_date": "2026-12-28", "leave_msg": "Medical appointment"},
        )
        leave = StudentLeave.objects.get(student__admin=self.student)
        response = self.login_as(self.admin).get("/student_leave_status")
        self.assertContains(response, "Medical appointment")
        self.assertContains(
            response, reverse("portal:student_leave_approve", args=[leave.pk])
        )

    def test_course_api_requires_csrf_and_allows_valid_form(self):
        client = self.login_as(self.admin, csrf=True)
        self.assertEqual(
            client.post("/add_course_form_api", {"course_name": "Physics"}).status_code,
            403,
        )
        client.get("/add_course")
        response = client.post(
            "/add_course_form_api",
            {
                "course_name": "Physics",
                "csrfmiddlewaretoken": client.cookies["csrftoken"].value,
            },
        )
        self.assertEqual(response.status_code, 201)
        self.assertTrue(Courses.objects.filter(course_name="Physics").exists())

    def test_all_business_routes_keep_explicit_role_boundaries(self):
        from ..urls import legacy_urlpatterns, urlpatterns
        from ..views import auth, people

        shared = {people.current_profile, people.profile_edit}
        clients = {
            "1": self.login_as(self.admin),
            "2": self.login_as(self.teacher),
            "3": self.login_as(self.student),
        }
        for namespace, routes in (("portal:", urlpatterns), ("", legacy_urlpatterns)):
            names = [route.name for route in routes]
            self.assertEqual(len(names), len(set(names)))
            for route in routes:
                view = route.callback
                if view.__module__ == auth.__name__ or view in shared:
                    continue
                roles = getattr(view, "allowed_roles", ())
                self.assertTrue(roles, route.name)
                url = reverse(
                    namespace + route.name,
                    kwargs={key: 1 for key in route.pattern.converters},
                )
                self.assertEqual(self.client.get(url).status_code, 302, route.name)
                for role, client in clients.items():
                    if role not in roles:
                        self.assertEqual(
                            client.get(url).status_code, 403, (role, route.name)
                        )
