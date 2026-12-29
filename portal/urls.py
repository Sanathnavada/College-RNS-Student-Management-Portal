from django.urls import path

from .views import academics, assessments, auth, feedback, leave, people

app_name = "portal"
urlpatterns = [
    path("accounts/login/", auth.login_view, name="login"),
    path("accounts/logout/", auth.logout_user, name="logout"),
    path("home/", people.current_profile, name="profile"),
    path("profile/edit/", people.profile_edit, name="profile_edit"),
    path("students/", people.manage_students, name="students"),
    path("students/new/", people.add_student, name="student_create"),
    path("students/<int:student_id>/edit/", people.edit_student, name="student_update"),
    path(
        "students/<int:student_id>/delete/",
        people.delete_student_confirm,
        name="student_delete",
    ),
    path("students/import/", people.add_student_excel_dump_view, name="student_import"),
    path("faculty/", people.manage_staff, name="faculty"),
    path("faculty/new/", people.add_staff, name="faculty_create"),
    path("faculty/<int:staff_id>/edit/", people.edit_staff, name="faculty_update"),
    path(
        "faculty/<int:staff_id>/delete/",
        people.delete_staff_confirm,
        name="faculty_delete",
    ),
    path("faculty/import/", people.add_staff_excel_dump_view, name="faculty_import"),
    path("administrators/", people.manage_admin, name="administrators"),
    path("administrators/new/", people.add_admin, name="administrator_create"),
    path(
        "administrators/<int:admin_id>/edit/",
        people.edit_admin,
        name="administrator_update",
    ),
    path(
        "administrators/<int:admin_id>/delete/",
        people.delete_admin_hod_confirm,
        name="administrator_delete",
    ),
    path("departments/", academics.manage_course, name="departments"),
    path("departments/new/", academics.add_course, name="department_create"),
    path(
        "departments/<int:course_id>/edit/",
        academics.edit_course,
        name="department_update",
    ),
    path(
        "departments/<int:course_id>/delete/",
        academics.delete_course_confirm,
        name="department_delete",
    ),
    path("subjects/", academics.manage_subject, name="subjects"),
    path("subjects/new/", academics.add_subject, name="subject_create"),
    path(
        "subjects/<int:subject_id>/edit/", academics.edit_subject, name="subject_update"
    ),
    path(
        "subjects/<int:subject_id>/delete/",
        academics.delete_subject_confirm,
        name="subject_delete",
    ),
    path("academic-years/", academics.manage_session, name="academic_years"),
    path("academic-years/new/", academics.add_session, name="academic_year_create"),
    path(
        "academic-years/<int:session_year_id>/edit/",
        academics.edit_session,
        name="academic_year_update",
    ),
    path(
        "academic-years/<int:session_id>/delete/",
        academics.delete_session_confirm,
        name="academic_year_delete",
    ),
    path("assessments/new/", assessments.add_results, name="assessment_create"),
    path(
        "assessments/schedule/",
        assessments.staff_view_test_details,
        name="assessment_schedule",
    ),
    path(
        "assessments/schedule/create/",
        assessments.add_testdetails_form_save,
        name="schedule_create",
    ),
    path(
        "assessments/schedule/<int:testdetails_id>/edit/",
        assessments.edit_testdetails,
        name="schedule_update",
    ),
    path("assessments/results/", assessments.staff_manage_testscore, name="results"),
    path(
        "assessments/results/<int:testscores_id>/edit/",
        assessments.edit_testscores,
        name="result_update",
    ),
    path("assessments/import/", assessments.excel_dump_view, name="marks_import"),
    path("my/results/", assessments.student_view_results, name="my_results"),
    path("my/schedule/", assessments.cie_schedule, name="my_schedule"),
    path("leave/students/", leave.student_leave_status, name="student_leave_review"),
    path("leave/faculty/", leave.staff_leave_status, name="faculty_leave_review"),
    path("leave/students/apply/", leave.student_apply_leave, name="student_leave"),
    path("leave/faculty/apply/", leave.staff_apply_leave, name="faculty_leave"),
    path(
        "leave/students/<str:leave_id>/approve/",
        leave.approve_student_leave,
        name="student_leave_approve",
    ),
    path(
        "leave/students/<str:leave_id>/reject/",
        leave.disapprove_student_leave,
        name="student_leave_reject",
    ),
    path(
        "leave/faculty/<str:leave_id>/approve/",
        leave.approve_staff_leave,
        name="faculty_leave_approve",
    ),
    path(
        "leave/faculty/<str:leave_id>/reject/",
        leave.disapprove_staff_leave,
        name="faculty_leave_reject",
    ),
    path(
        "feedback/students/",
        feedback.replyto_student_feedback,
        name="student_feedback_review",
    ),
    path(
        "feedback/faculty/",
        feedback.replyto_staff_feedback,
        name="faculty_feedback_review",
    ),
    path(
        "feedback/students/submit/", feedback.student_feedback, name="student_feedback"
    ),
    path("feedback/faculty/submit/", feedback.staff_feedback, name="faculty_feedback"),
    path(
        "feedback/students/reply/",
        feedback.student_feedback_reply_msg,
        name="student_feedback_reply",
    ),
    path(
        "feedback/faculty/reply/",
        feedback.staff_feedback_reply_msg,
        name="faculty_feedback_reply",
    ),
]

# Compatibility paths keep old bookmarks and POST bodies valid.
legacy_urlpatterns = [
    path("", auth.show_login, name="show_login"),
    path("get_user_details", auth.user_details, name="getuserdetails"),
    path("logout_user", auth.logout_user, name="logout_user"),
    path("doLogin", auth.login_submit, name="do_login"),
    path("admin_home", people.hod_profile, name="hod_profile_legacy_4"),
    path("student_home", people.student_profile, name="student_profile_legacy_5"),
    path("add_admin", people.add_admin, name="add_admin"),
    path("add_staff", people.add_staff, name="add_staff"),
    path("add_course", academics.add_course, name="add_course"),
    path("add_student", people.add_student, name="add_student"),
    path("add_subject", academics.add_subject, name="add_subject"),
    path("manage_admin", people.manage_admin, name="manage_admin"),
    path("manage_course", academics.manage_course, name="manage_course"),
    path("delete_course", academics.delete_course, name="delete_course"),
    path(
        "delete_course_confirm/<str:course_id>/",
        academics.delete_course_confirm,
        name="delete_course_confirm",
    ),
    path("hod_profile", people.hod_profile, name="hod_profile"),
    path(
        "edit_hod_profile_form",
        people.edit_hod_profile_form,
        name="edit_hod_profile_form",
    ),
    path("hod_edit_profile", people.hod_edit_profile, name="hod_edit_profile"),
    path("delete_staff", people.delete_staff, name="delete_staff"),
    path(
        "delete_staff_confirm/<str:staff_id>",
        people.delete_staff_confirm,
        name="delete_staff_confirm",
    ),
    path("delete_student", people.delete_student, name="delete_student"),
    path(
        "delete_student_confirm/<str:student_id>",
        people.delete_student_confirm,
        name="delete_student_confirm",
    ),
    path("delete_subject", academics.delete_subject, name="delete_subject"),
    path(
        "delete_subject_confirm/<str:subject_id>",
        academics.delete_subject_confirm,
        name="delete_subject_confirm",
    ),
    path("delete_session", academics.delete_session, name="delete_session"),
    path(
        "delete_session_confirm/<str:session_id>",
        academics.delete_session_confirm,
        name="delete_session_confirm",
    ),
    path("delete_admin", people.delete_admin_hod, name="delete_admin_hod"),
    path(
        "delete_admin_confirm/<str:admin_id>",
        people.delete_admin_hod_confirm,
        name="delete_admin_hod_confirm",
    ),
    path("edit_subject/<str:subject_id>", academics.edit_subject, name="edit_subject"),
    path("edit_course/<str:course_id>", academics.edit_course, name="edit_course"),
    path("add_session", academics.add_session, name="add_session"),
    path("manage_session", academics.manage_session, name="manage_session"),
    path("staff_home", people.staff_profile, name="staff_profile_legacy_32"),
    path("get_students", people.get_students, name="get_students"),
    path(
        "staff_view_test_details",
        assessments.staff_view_test_details,
        name="staff_view_test_details",
    ),
    path(
        "staff_apply_leave_save",
        leave.staff_apply_leave_save,
        name="staff_apply_leave_save",
    ),
    path("staff_apply_leave", leave.staff_apply_leave, name="staff_apply_leave"),
    path("staff_feedback", feedback.staff_feedback, name="staff_feedback"),
    path(
        "staff_send_feedback_save",
        feedback.staff_send_feedback_save,
        name="staff_send_feedback_save",
    ),
    path("staff_profile", people.staff_profile, name="staff_profile"),
    path("staff_profile_save", people.staff_profile_save, name="staff_profile_save"),
    path("staff_edit_profile", people.staff_edit_profile, name="staff_edit_profile"),
    path(
        "replyto_staff_feedback",
        feedback.replyto_staff_feedback,
        name="replyto_staff_feedback",
    ),
    path(
        "replyto_student_feedback",
        feedback.replyto_student_feedback,
        name="replyto_student_feedback",
    ),
    path(
        "student_feedback_reply_msg",
        feedback.student_feedback_reply_msg,
        name="student_feedback_reply_msg",
    ),
    path(
        "staff_feedback_reply_msg",
        feedback.staff_feedback_reply_msg,
        name="staff_feedback_reply_msg",
    ),
    path(
        "student_view_results",
        assessments.student_view_results,
        name="student_view_results",
    ),
    path("student_apply_leave", leave.student_apply_leave, name="student_apply_leave"),
    path(
        "student_apply_leave_save",
        leave.student_apply_leave_save,
        name="student_apply_leave_save",
    ),
    path("student_feedback", feedback.student_feedback, name="student_feedback"),
    path(
        "student_send_feedback_save",
        feedback.student_send_feedback_save,
        name="student_send_feedback_save",
    ),
    path("student_profile", people.student_profile, name="student_profile"),
    path(
        "student_edit_profile", people.student_edit_profile, name="student_edit_profile"
    ),
    path(
        "student_edit_profile_save",
        people.edit_student_profile_save,
        name="edit_student_profile_save",
    ),
    path(
        "student_profile_save", people.student_profile_save, name="student_profile_save"
    ),
    path("cie_schedule", assessments.cie_schedule, name="cie_schedule"),
    path(
        "add_student_form_save",
        people.add_student_form_save,
        name="add_student_form_save",
    ),
    path("add_staff_form_save", people.add_staff_form_save, name="add_staff_form_save"),
    path("add_admin_form_save", people.add_admin_form_save, name="add_admin_form_save"),
    path(
        "add_course_form_api", academics.add_course_form_api, name="add_course_form_api"
    ),
    path(
        "add_subject_form_save",
        academics.add_subject_form_save,
        name="add_subject_form_save",
    ),
    path(
        "add_session_form_api",
        academics.add_session_form_api,
        name="add_session_form_api",
    ),
    path(
        "courses/<int:course_id>/update/", academics.update_course, name="update-course"
    ),
    path(
        "edittestdetails/<int:testdetails_id>/update/",
        assessments.edit_testdetails,
        name="edit_testdetails_legacy_63",
    ),
    path(
        "edit_testdetails_form",
        assessments.edit_testdetails_form,
        name="edit_testdetails_form",
    ),
    path("edit_admin/<str:admin_id>/", people.edit_admin, name="edit_admin"),
    path("edit_admin_save/", people.edit_admin_form, name="edit_admin_save"),
    path("edit_staff/<str:staff_id>", people.edit_staff, name="edit_staff"),
    path("edit_staff_save", people.edit_staff_form, name="edit_staff_save"),
    path("edit_student/<str:student_id>", people.edit_student, name="edit_student"),
    path("edit_student_save", people.edit_student_form, name="edit_student_save"),
    path("edit_subject_save", academics.edit_subject_form, name="edit_subject_save"),
    path(
        "edit_session/<int:session_year_id>/",
        academics.edit_session,
        name="edit_session",
    ),
    path(
        "student_leave_status", leave.student_leave_status, name="student_leave_status"
    ),
    path("staff_leave_status", leave.staff_leave_status, name="staff_leave_status"),
    path(
        "approve_student_leave/<str:leave_id>",
        leave.approve_student_leave,
        name="approve_student_leave",
    ),
    path(
        "disapprove_student_leave/<str:leave_id>",
        leave.disapprove_student_leave,
        name="disapprove_student_leave",
    ),
    path(
        "approve_staff_leave/<str:leave_id>",
        leave.approve_staff_leave,
        name="approve_staff_leave",
    ),
    path(
        "disapprove_staff_leave/<str:leave_id>",
        leave.disapprove_staff_leave,
        name="disapprove_staff_leave",
    ),
    path("manage_subject", academics.manage_subject, name="manage_subject"),
    path("get_subjects_list", academics.get_subjects_list, name="get_subjects_list"),
    path("manage_students", people.manage_students, name="manage_students"),
    path("get_students_list", people.get_students_list, name="get_students_list"),
    path("manage_staff", people.manage_staff, name="manage_staff"),
    path("get_staff_list", people.get_staff_list, name="get_staff_list"),
    path("get_test_details", assessments.get_test_details, name="get_test_details"),
    path(
        "edit_testscores/<int:testscores_id>/",
        assessments.edit_testscores,
        name="edit_testscores",
    ),
    path(
        "filter_for_edit_results",
        assessments.filter_for_edit_results,
        name="filter_for_edit_results",
    ),
    path(
        "staff_manage_testscore",
        assessments.staff_manage_testscore,
        name="staff_manage_testscore",
    ),
    path(
        "edit_testdetails/<int:testdetails_id>/",
        assessments.edit_testdetails,
        name="edit_testdetails",
    ),
    path(
        "add_testdetails_form_save",
        assessments.add_testdetails_form_save,
        name="add_testdetails_form_save",
    ),
    path("excel_dump_view", assessments.excel_dump_view, name="excel_dump_view"),
    path("add_results", assessments.add_results, name="add_results"),
    path(
        "add_staff_excel_dump",
        people.add_staff_excel_dump_view,
        name="add_staff_excel_dump_view",
    ),
    path(
        "add_student_excel_dump",
        people.add_student_excel_dump_view,
        name="add_student_excel_dump_view",
    ),
]
