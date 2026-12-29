from io import BytesIO
from unittest.mock import patch
from django.contrib.auth import authenticate
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse, resolve
from django.contrib.messages import get_messages
from ..models import (CustomUser, Courses, Staff, Students, AdminHOD, Subjects,
                     SessionYearModel, TestScores, TestDetails, StudentLeave, StaffLeave)
from ..serializers import CustomUserSerializer
from ..forms import ScoreForm
import pandas as pd
from . import PortalTestCase

@override_settings(CIE_SCORE_MAX=50, FINAL_SCORE_MAX=100)
class WorkflowTests(PortalTestCase):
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
                with patch('student_management_app.views.assessments.pd.read_excel', return_value=pd.DataFrame([valid, invalid])):
                    client.post('/excel_dump_view', {'file': upload})
                self.assertEqual(TestScores.objects.count(), 2)
        with patch('student_management_app.views.assessments.pd.read_excel', return_value=pd.DataFrame([valid])):
            client.post('/excel_dump_view', {'file': SimpleUploadedFile('marks.xlsx', b'placeholder')})
        self.assertEqual(TestScores.objects.count(), 3)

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

