from django.test import Client, TestCase

from ..models import (
    AdminHOD,
    Courses,
    CustomUser,
    SessionYearModel,
    Staff,
    Students,
    Subjects,
    TestDetails,
    TestScores,
)


class PortalTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.course = Courses.objects.create(course_name="Engineering")
        cls.year = SessionYearModel.objects.create(
            session_start_year="2026-08-01", session_end_year="2027-07-31"
        )
        cls.admin = cls.user("admin", "1")
        cls.teacher = cls.user("teacher", "2")
        cls.other_teacher = cls.user("other_teacher", "2")
        cls.student = cls.user("student", "3")
        cls.other_student = cls.user("other_student", "3")
        AdminHOD.objects.create(admin=cls.admin, department=cls.course)
        Staff.objects.create(admin=cls.teacher, department=cls.course)
        Staff.objects.create(admin=cls.other_teacher, department=cls.course)
        for user in (cls.student, cls.other_student):
            Students.objects.create(
                admin=user,
                course_id=cls.course,
                session_year_id=cls.year,
                gender="Demo",
                address="Demo",
            )
        cls.subject = Subjects.objects.create(
            subject_name="Databases",
            subject_code="CS101",
            course_id=cls.course,
            staff_id=cls.teacher,
        )
        cls.other_subject = Subjects.objects.create(
            subject_name="Networks",
            subject_code="CS102",
            course_id=cls.course,
            staff_id=cls.other_teacher,
        )
        cls.score = TestScores.objects.create(
            subject_code=cls.subject,
            usn=cls.student,
            test1=20,
            test2=25,
            test3=30,
            final=75,
            attendance=90,
        )
        cls.other_score = TestScores.objects.create(
            subject_code=cls.other_subject,
            usn=cls.student,
            test1=20,
            test2=25,
            test3=30,
            final=75,
            attendance=90,
        )
        cls.details = TestDetails.objects.create(
            subject_code=cls.subject,
            semester=1,
            test1_date="2026-09-01",
            test2_date="2026-10-01",
            test3_date="2026-11-01",
        )
        cls.other_details = TestDetails.objects.create(
            subject_code=cls.other_subject,
            semester=1,
            test1_date="2026-09-01",
            test2_date="2026-10-01",
            test3_date="2026-11-01",
        )

    @staticmethod
    def user(name, role):
        return CustomUser.objects.create_user(
            username=name,
            email=name + "@college.local",
            password="CollegeDemo123!",
            user_type=role,
        )

    def login_as(self, user, csrf=False):
        client = Client(enforce_csrf_checks=csrf)
        client.force_login(user)
        return client
