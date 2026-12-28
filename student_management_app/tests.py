from io import BytesIO
from unittest.mock import patch
from django.contrib.auth import authenticate
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse, resolve
from django.contrib.messages import get_messages
from .models import (CustomUser, Courses, Staff, Students, AdminHOD, Subjects,
                     SessionYearModel, TestScores, TestDetails, StudentLeave, StaffLeave)
from .serializers import CustomUserSerializer
from .forms import ScoreForm
import pandas as pd


@override_settings(CIE_SCORE_MAX=50, FINAL_SCORE_MAX=100)
class PortalWorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.course = Courses.objects.create(course_name='Engineering')
        cls.year = SessionYearModel.objects.create(session_start_year='2026-08-01', session_end_year='2027-07-31')
        cls.admin = cls.user('admin', '1')
        cls.teacher = cls.user('teacher', '2')
        cls.other_teacher = cls.user('other_teacher', '2')
        cls.student = cls.user('student', '3')
        cls.other_student = cls.user('other_student', '3')
        AdminHOD.objects.create(admin=cls.admin, department=cls.course)
        Staff.objects.create(admin=cls.teacher, department=cls.course)
        Staff.objects.create(admin=cls.other_teacher, department=cls.course)
        for user in (cls.student, cls.other_student):
            Students.objects.create(admin=user, course_id=cls.course, session_year_id=cls.year, gender='Demo', address='Demo')
        cls.subject = Subjects.objects.create(subject_name='Databases', subject_code='CS101', course_id=cls.course, staff_id=cls.teacher)
        cls.other_subject = Subjects.objects.create(subject_name='Networks', subject_code='CS102', course_id=cls.course, staff_id=cls.other_teacher)
        cls.score = TestScores.objects.create(subject_code=cls.subject, usn=cls.student, test1=20, test2=25, test3=30, final=75, attendance=90)
        cls.other_score = TestScores.objects.create(subject_code=cls.other_subject, usn=cls.student, test1=20, test2=25, test3=30, final=75, attendance=90)
        cls.details = TestDetails.objects.create(subject_code=cls.subject, semester=1, test1_date='2026-09-01', test2_date='2026-10-01', test3_date='2026-11-01')
        cls.other_details = TestDetails.objects.create(subject_code=cls.other_subject, semester=1, test1_date='2026-09-01', test2_date='2026-10-01', test3_date='2026-11-01')

    @staticmethod
    def user(name, role):
        return CustomUser.objects.create_user(username=name, email=name + '@college.local', password='CollegeDemo123!', user_type=role)

    def login_as(self, user, csrf=False):
        client = Client(enforce_csrf_checks=csrf)
        client.force_login(user)
        return client

    def test_active_login_and_inactive_account_rejection(self):
        self.assertEqual(authenticate(username=self.teacher.email, password='CollegeDemo123!'), self.teacher)
        self.teacher.is_active = False
        self.teacher.save()
        self.assertIsNone(authenticate(username=self.teacher.email, password='CollegeDemo123!'))
        self.assertEqual(self.client.post('/doLogin', {'email': self.teacher.email, 'password': 'CollegeDemo123!'}).url, '/')

    def test_ambiguous_or_missing_email_fails_cleanly(self):
        duplicate = self.user('duplicate', '2')
        duplicate.email = self.teacher.email
        duplicate.save()
        self.assertIsNone(authenticate(username=self.teacher.email, password='CollegeDemo123!'))
        self.assertIsNone(authenticate(username='', password='CollegeDemo123!'))

    def test_serializer_hashes_password_and_does_not_expose_it(self):
        serializer = CustomUserSerializer(self.student, data={'password': 'ChangedPassword123!'}, partial=True)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        user = serializer.save()
        self.assertTrue(user.check_password('ChangedPassword123!'))
        self.assertNotIn('password', serializer.data)
        encoded = user.password
        serializer = CustomUserSerializer(user, data={'first_name': 'Updated'}, partial=True)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.save().password, encoded)

    def test_staff_can_edit_own_scores_but_not_another_subject(self):
        client = self.login_as(self.teacher)
        own = reverse('edit_testscores', args=[self.score.pk])
        other = reverse('edit_testscores', args=[self.other_score.pk])
        self.assertEqual(client.get(own).status_code, 200)
        self.assertEqual(client.get(other).status_code, 404)
        self.assertEqual(client.post(other, {'test1': 40, 'test2': 40, 'test3': 40, 'attendance': 95}).status_code, 404)
        self.assertEqual(client.post(own, {'test1': 40.5, 'test2': 40, 'test3': 40, 'attendance': 95}).status_code, 302)
        self.score.refresh_from_db()
        self.other_score.refresh_from_db()
        self.assertEqual(self.score.test1, 40.5)
        self.assertEqual(self.other_score.test1, 20)

    def test_staff_lists_only_assigned_subjects_and_scores(self):
        client = self.login_as(self.teacher)
        self.assertEqual(list(client.get('/add_results').context['subjects']), [self.subject])
        self.assertEqual(list(client.get('/filter_for_edit_results').context['subcodes']), [self.subject])
        response = client.post('/staff_manage_testscore', {'department': 'Engineering', 'subject_code': self.other_subject.subject_code})
        self.assertEqual(list(response.context['tests']), [])

    def test_staff_cannot_edit_or_reassign_another_teachers_schedule(self):
        client = self.login_as(self.teacher)
        self.assertEqual(client.get(reverse('edit_testdetails', args=[self.other_details.pk])).status_code, 404)
        response = client.post(reverse('edit_testdetails', args=[self.details.pk]), {'subject_code': self.other_subject.subject_code, 'semester': 1, 'test1_date': '2026-09-01', 'test2_date': '2026-10-01', 'test3_date': '2026-11-01'})
        self.assertEqual(response.status_code, 404)
        response = client.post('/add_testdetails_form_save', {'subject_code': self.other_subject.subject_code})
        self.assertEqual(response.status_code, 404)

    def test_invalid_scores_do_not_change_any_fields(self):
        client = self.login_as(self.teacher)
        for field, invalid in [('test1', -1), ('test2', 51), ('test3', 'nan'), ('attendance', 101), ('attendance', 'inf'), ('test1', '')]:
            with self.subTest(field=field, value=invalid):
                payload = {'test1': 40, 'test2': 40, 'test3': 40, 'attendance': 90}
                payload[field] = invalid
                client.post(reverse('edit_testscores', args=[self.score.pk]), payload)
                self.score.refresh_from_db()
                self.assertEqual((self.score.test1, self.score.test2, self.score.test3, self.score.attendance), (20, 25, 30, 90))

    def test_score_limits_are_configurable(self):
        payload = {'test1': 75, 'test2': 75, 'test3': 75, 'final': 90, 'attendance': 100}
        self.assertFalse(ScoreForm(payload).is_valid())
        with override_settings(CIE_SCORE_MAX=100):
            self.assertTrue(ScoreForm(payload).is_valid())
        payload['final'] = 101
        self.assertFalse(ScoreForm(payload).is_valid())

    def test_import_is_atomic_and_checks_permissions_and_values(self):
        client = self.login_as(self.teacher)
        valid = {'subject_code': 'CS101', 'usn': 'other_student', 'test1': 40, 'test2': 40, 'test3': 40, 'final': 80, 'attendance': 90}
        for invalid in [dict(valid, subject_code='CS102'), dict(valid, test1=51), dict(valid, final=float('inf')), dict(valid, attendance=-1)]:
            with self.subTest(invalid=invalid):
                upload = SimpleUploadedFile('marks.xlsx', b'placeholder')
                with patch('student_management_app.StaffViews.pd.read_excel', return_value=pd.DataFrame([valid, invalid])):
                    client.post('/excel_dump_view', {'file': upload})
                self.assertEqual(TestScores.objects.count(), 2)
        with patch('student_management_app.StaffViews.pd.read_excel', return_value=pd.DataFrame([valid])):
            client.post('/excel_dump_view', {'file': SimpleUploadedFile('marks.xlsx', b'placeholder')})
        self.assertEqual(TestScores.objects.count(), 3)

    def test_admin_approvals_require_post_and_csrf(self):
        student_profile = Students.objects.get(admin=self.student)
        staff_profile = Staff.objects.get(admin=self.teacher)
        for model, relation, profile, routes in [
            (StudentLeave, 'student', student_profile, ['approve_student_leave', 'disapprove_student_leave']),
            (StaffLeave, 'staff_id', staff_profile, ['approve_staff_leave', 'disapprove_staff_leave'])]:
            for route in routes:
                leave = model.objects.create(**{relation: profile}, leave_date='2026-12-28', leave_message='Demo', leave_status=0)
                url = reverse(route, args=[leave.pk])
                client = self.login_as(self.admin, csrf=True)
                self.assertEqual(client.get(url).status_code, 405)
                self.assertEqual(client.post(url).status_code, 403)
                client.get('/student_leave_status')
                token = client.cookies['csrftoken'].value
                self.assertEqual(client.post(url, {'csrfmiddlewaretoken': token}).status_code, 302)
                leave.refresh_from_db()
                self.assertEqual(leave.leave_status, 2 if route.startswith('disapprove') else 1)

    def test_delete_requires_post_csrf_and_returns_to_existing_list(self):
        for route, model, payload, target in [
            ('/delete_course', Courses, {'course_id': self.course.pk}, '/manage_course'),
            ('/delete_staff', Staff, {'staff_id': Staff.objects.get(admin=self.other_teacher).pk}, '/get_staff_list'),
            ('/delete_student', Students, {'student_id': Students.objects.get(admin=self.other_student).pk}, '/get_students_list'),
            ('/delete_subject', Subjects, {'subject_id': self.other_subject.pk}, '/get_subjects_list'),
            ('/delete_session', SessionYearModel, {'session_id': self.year.pk}, '/manage_session'),
            ('/delete_admin', AdminHOD, {'admin_id': AdminHOD.objects.get(admin=self.admin).pk}, '/manage_admin')]:
            client = self.login_as(self.admin, csrf=True)
            self.assertEqual(client.get(route).status_code, 405)
            self.assertEqual(client.post(route, payload).status_code, 403)
        expendable = Courses.objects.create(course_name='Temporary')
        client.get('/add_course')
        token = client.cookies['csrftoken'].value
        response = client.post('/delete_course', {'course_id': expendable.pk, 'csrfmiddlewaretoken': token})
        self.assertEqual(response.url, '/manage_course')
        self.assertFalse(Courses.objects.filter(pk=expendable.pk).exists())

    def test_admin_cannot_delete_own_account(self):
        client = self.login_as(self.admin)
        response = client.post('/delete_admin', {'admin_id': AdminHOD.objects.get(admin=self.admin).pk})
        self.assertEqual(response.url, '/manage_admin')
        self.assertTrue(CustomUser.objects.filter(pk=self.admin.pk).exists())

    def test_cross_role_access_is_forbidden(self):
        for user, url in [(self.student, '/add_results'), (self.teacher, '/student_leave_status'), (self.admin, '/add_results')]:
            self.assertEqual(self.login_as(user).get(url).status_code, 403)
        self.assertEqual(self.client.get('/add_results').status_code, 302)

    def test_student_profile_ignores_submitted_identity(self):
        client = self.login_as(self.student)
        response = client.post('/student_edit_profile_save', {
            'student_id': self.other_student.pk, 'username': 'hijacked', 'email': 'changed@example.com',
            'first_name': 'Updated', 'last_name': 'Student', 'address': 'Campus', 'gender': 'Demo',
            'father_num': 0, 'mother_num': 0, 'gaurdian_num': ''})
        self.assertEqual(response.url, '/student_edit_profile')
        self.student.refresh_from_db()
        self.other_student.refresh_from_db()
        self.assertEqual(self.student.first_name, 'Updated')
        self.assertEqual(self.student.email, 'student@college.local')
        self.assertEqual(self.other_student.username, 'other_student')

    def test_student_password_change_keeps_session(self):
        client = self.login_as(self.student)
        response = client.post('/student_profile_save', {'first_name': 'Student', 'last_name': 'Demo', 'address': 'Campus', 'gender': 'Demo', 'father_num': 0, 'mother_num': 0, 'password': 'ChangedCollege123!'}, follow=True)
        self.assertEqual(response.status_code, 200)
        self.student.refresh_from_db()
        self.assertTrue(self.student.check_password('ChangedCollege123!'))
        self.assertEqual(client.get('/student_profile').status_code, 200)

    def test_navigation_destinations_resolve_and_load_for_each_role(self):
        from html.parser import HTMLParser
        class Links(HTMLParser):
            def __init__(self):
                super().__init__()
                self.links = []
            def handle_starttag(self, tag, attrs):
                if tag == 'a':
                    self.links.append(dict(attrs).get('href', ''))
        for user, home in [(self.admin, '/hod_profile'), (self.teacher, '/staff_profile'), (self.student, '/student_profile')]:
            client = self.login_as(user)
            response = client.get(home)
            self.assertEqual(response.status_code, 200)
            parser = Links()
            parser.feed(response.content.decode())
            self.assertNotIn('', parser.links)
            self.assertNotIn('Notifications', response.content.decode())
            for link in set(parser.links):
                if link.startswith('/'):
                    with self.subTest(user=user.username, link=link):
                        resolve(link)
                        self.assertEqual(client.get(link, follow=True).status_code, 200)


    def test_feedback_replies_require_csrf_and_still_work(self):
        from .models import FeedbackStudent, FeedbackStaff
        for model, relation, profile, page, endpoint in [
            (FeedbackStudent, 'student_id', Students.objects.get(admin=self.student), '/replyto_student_feedback', '/student_feedback_reply_msg'),
            (FeedbackStaff, 'staff_id', Staff.objects.get(admin=self.teacher), '/replyto_staff_feedback', '/staff_feedback_reply_msg')]:
            feedback = model.objects.create(**{relation: profile}, feedback='Demo', feedback_reply='')
            client = self.login_as(self.admin, csrf=True)
            self.assertEqual(client.post(endpoint, {'id': feedback.pk, 'message': 'Reply'}).status_code, 403)
            self.assertEqual(client.get(page).status_code, 200)
            response = client.post(endpoint, {'id': feedback.pk, 'message': 'Reply', 'csrfmiddlewaretoken': client.cookies['csrftoken'].value})
            self.assertEqual(response.content, b'True')
            feedback.refresh_from_db()
            self.assertEqual(feedback.feedback_reply, 'Reply')

    def test_logout_requires_post_and_csrf(self):
        client = self.login_as(self.student, csrf=True)
        self.assertEqual(client.get('/logout_user').status_code, 405)
        self.assertEqual(client.post('/logout_user').status_code, 403)
        client.get('/student_profile')
        response = client.post('/logout_user', {'csrfmiddlewaretoken': client.cookies['csrftoken'].value})
        self.assertEqual(response.url, '/')
        self.assertNotIn('_auth_user_id', client.session)

    def test_real_excel_upload_and_student_result_visibility(self):
        client = self.login_as(self.teacher)
        workbook = BytesIO()
        pd.DataFrame([{'subject_code': 'CS101', 'usn': 'other_student', 'test1': 45, 'test2': 42, 'test3': 40, 'final': 85, 'attendance': 92}]).to_excel(workbook, index=False, sheet_name='Sheet1')
        response = client.post('/excel_dump_view', {'file': SimpleUploadedFile('marks.xlsx', workbook.getvalue())})
        self.assertEqual(response.status_code, 302)
        score = TestScores.objects.get(subject_code=self.subject, usn=self.other_student)
        self.assertEqual(score.test1, 45)
        student_client = self.login_as(self.other_student)
        response = student_client.get('/student_view_results')
        self.assertEqual(list(response.context['test_scores']), [score])

    def test_student_leave_submission_and_admin_identity_display(self):
        client = self.login_as(self.student)
        client.post('/student_apply_leave_save', {'leave_date': '2026-12-28', 'leave_msg': 'Medical appointment'})
        leave = StudentLeave.objects.get(student__admin=self.student)
        response = self.login_as(self.admin).get('/student_leave_status')
        self.assertContains(response, 'Medical appointment')
        self.assertContains(response, f'/approve_student_leave/{leave.pk}')

    def test_admin_confirmation_pages_and_deletion_redirects(self):
        client = self.login_as(self.admin)
        for role, model, prefix in [('2', Staff, 'staff'), ('3', Students, 'student'), ('1', AdminHOD, 'admin')]:
            user = self.user('disposable_' + prefix, role)
            if model is Students:
                profile = model.objects.create(admin=user, course_id=self.course, session_year_id=self.year, gender='Demo', address='Demo')
            else:
                profile = model.objects.create(admin=user, department=self.course)
            name = 'delete_admin_hod_confirm' if prefix == 'admin' else 'delete_' + prefix + '_confirm'
            self.assertEqual(client.get(reverse(name, args=[user.pk])).status_code, 200)
            response = client.post('/delete_' + prefix, {prefix + '_id': profile.pk}, follow=True)
            self.assertEqual(response.status_code, 200)
            self.assertFalse(CustomUser.objects.filter(pk=user.pk).exists())

    def test_course_api_requires_csrf_and_allows_valid_form(self):
        client = self.login_as(self.admin, csrf=True)
        self.assertEqual(client.post('/add_course_form_api', {'course_name': 'Physics'}).status_code, 403)
        client.get('/add_course')
        response = client.post('/add_course_form_api', {'course_name': 'Physics', 'csrfmiddlewaretoken': client.cookies['csrftoken'].value})
        self.assertEqual(response.status_code, 201)
        self.assertTrue(Courses.objects.filter(course_name='Physics').exists())


    def test_populated_management_links_resolve(self):
        from html.parser import HTMLParser
        class Links(HTMLParser):
            def __init__(self):
                super().__init__()
                self.links = []
            def handle_starttag(self, tag, attrs):
                href = dict(attrs).get('href', '')
                if tag == 'a' and href.startswith('/'):
                    self.links.append(href)
        cases = [
            (self.admin, '/manage_admin', {}),
            (self.admin, '/manage_course', {}),
            (self.admin, '/manage_session', {}),
            (self.admin, '/manage_staff', {'department': 'Engineering'}),
            (self.admin, '/manage_students', {'department': 'Engineering'}),
            (self.teacher, '/staff_manage_testscore', {'department': 'Engineering', 'subject_code': 'CS101'}),
            (self.teacher, '/staff_view_test_details', {'department': 'Engineering', 'semester': 1})]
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
        from .models import FeedbackStudent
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
