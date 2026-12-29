from ..services.imports import write_workbook, workbook_bytes
from io import BytesIO
from unittest.mock import patch
from django.contrib.auth import authenticate
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse, resolve
from django.contrib.messages import get_messages
from ..models import (CustomUser, Courses, Staff, Students, AdminHOD, Subjects,
                     SessionYearModel, TestScores, TestDetails, StudentLeave, StaffLeave)
from ..services.people import save_person
from ..forms import AccountForm
from ..forms import ScoreForm

class DemoInitializationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        import tempfile
        from django.core.management import call_command
        from io import StringIO
        from pathlib import Path
        cls.samples = tempfile.TemporaryDirectory(prefix='rns-demo-test-')
        cls.addClassCleanup(cls.samples.cleanup)
        call_command('seed_demo', samples_dir=Path(cls.samples.name), stdout=StringIO())

    def seed_again(self):
        from django.core.management import call_command
        from pathlib import Path
        from io import StringIO
        call_command('seed_demo', samples_dir=Path(self.samples.name), stdout=StringIO())

    def sign_in(self, email):
        client = Client(enforce_csrf_checks=True)
        client.get('/')
        response = client.post('/doLogin', {'email': email, 'password': 'RnsDemo123!', 'csrfmiddlewaretoken': client.cookies['csrftoken'].value}, follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn('_auth_user_id', client.session)
        return client

    def post(self, client, path, payload):
        return client.post(path, dict(payload, csrfmiddlewaretoken=client.cookies['csrftoken'].value), follow=True)

    def test_seed_is_connected_and_preserves_changes_on_repeat(self):
        self.assertEqual(Courses.objects.count(), 3)
        self.assertEqual(Staff.objects.count(), 6)
        self.assertEqual(Students.objects.count(), 18)
        self.assertEqual(Subjects.objects.count(), 9)
        self.assertEqual(TestScores.objects.count(), 51)
        models = [CustomUser, Courses, Staff, Students, Subjects, TestDetails, TestScores, StudentLeave, StaffLeave]
        before = [model.objects.count() for model in models]
        score = TestScores.objects.first()
        score.test1 = 12
        score.save()
        leave = StudentLeave.objects.filter(leave_status=0).first()
        leave.leave_status = 1
        leave.save()
        user = CustomUser.objects.get(username='demo_staff')
        user.set_password('RecruiterChanged123!')
        user.save()
        self.seed_again()
        self.assertEqual(before, [model.objects.count() for model in models])
        score.refresh_from_db(); leave.refresh_from_db(); user.refresh_from_db()
        self.assertEqual(score.test1, 12)
        self.assertEqual(leave.leave_status, 1)
        self.assertTrue(user.check_password('RecruiterChanged123!'))

    def test_seed_refuses_non_demo_settings(self):
        from django.core.management.base import CommandError
        with override_settings(DEMO_MODE=False), self.assertRaises(CommandError):
            self.seed_again()

    def test_full_admin_faculty_student_workflow_with_real_workbooks(self):
        from pathlib import Path
        from ..models import FeedbackStudent
        admin = self.sign_in('admin@rns.local')
        department = Courses.objects.get(course_name='Computer Science')
        year = SessionYearModel.objects.get()
        response = self.post(admin, '/add_student_form_save', {
            'username': 'RNSDEMO_MANUAL', 'email': 'manual@rns-demo.test', 'password': 'RnsDemo123!',
            'first_name': 'Manual', 'last_name': 'Example', 'gender': 'F', 'section': 'A',
            'address': 'Bengaluru', 'course_id': department.pk, 'session_year_id_id': year.pk,
            'father_num': '', 'mother_num': '', 'gaurdian_num': ''})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Students.objects.filter(admin__username='RNSDEMO_MANUAL').exists())
        for kind, endpoint, username, model in [
            ('students', '/add_student_excel_dump', 'RNSDEMO_IMPORT', Students),
            ('faculty', '/add_staff_excel_dump', 'RNSDEMO_F_IMPORT', Staff)]:
            workbook = Path(self.samples.name, kind + '-import.xlsx').read_bytes()
            response = self.post(admin, endpoint, {'excel_file': SimpleUploadedFile(kind + '.xlsx', workbook)})
            self.assertEqual(response.status_code, 200)
            self.assertTrue(model.objects.filter(admin__username=username).exists())

        faculty = self.sign_in('staff@rns.local')
        workbook = Path(self.samples.name, 'marks-import.xlsx').read_bytes()
        response = self.post(faculty, '/excel_dump_view', {'file': SimpleUploadedFile('marks.xlsx', workbook)})
        self.assertEqual(response.status_code, 200)
        imported = TestScores.objects.get(subject_code_id='DEMO-CS301', usn_id='RNSDEMO003')
        self.assertEqual(imported.test1, 42)
        recipient = self.sign_in('student3@rns-demo.test')
        response = recipient.get('/student_view_results')
        self.assertContains(response, 'DEMO-CS301')
        self.assertContains(response, '42.0')

        student = self.sign_in('student@rns.local')
        self.post(student, '/student_apply_leave_save', {'leave_date': '2027-02-01', 'leave_msg': 'Workflow test leave'})
        leave = StudentLeave.objects.get(leave_message='Workflow test leave')
        self.post(admin, reverse('approve_student_leave', args=[leave.pk]), {})
        leave.refresh_from_db()
        self.assertEqual(leave.leave_status, 1)
        self.assertContains(student.get('/student_apply_leave'), 'Approved')
        self.post(student, '/student_send_feedback_save', {'feedback_msg': 'Please confirm the demo lab schedule.'})
        feedback = FeedbackStudent.objects.get(feedback='Please confirm the demo lab schedule.')
        self.post(admin, '/student_feedback_reply_msg', {'id': feedback.pk, 'message': 'The demo lab is confirmed for Monday.'})
        self.assertContains(student.get('/student_feedback'), 'The demo lab is confirmed for Monday.')
