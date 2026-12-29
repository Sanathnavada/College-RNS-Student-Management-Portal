# Repository architecture and cleanup record

Implemented on 29 December 2026, from baseline `5d4cecd`, on `refactor/repository-cleanup`. This remains one Django application and an RNSIT portal. The [approved detailed implementation plan](implementation_plan.md) is retained as project material.

## Directory responsibilities

```text
README.md                 setup, demo credentials and walkthrough
manage.py                 single Django entry point
requirements.txt          unified application, browser-check and lint dependencies
setup_demo.ps1 / .sh      one-command setup and start
config/                   one settings file, project URLs, ASGI/WSGI
portal/
  apps.py                 package name portal, historical database label retained
  models.py / forms.py    existing models and shared validated input
  backends.py             email authentication
  permissions.py          explicit administrator/faculty/student access
  urls.py                 canonical resource routes and legacy adapters
  views/                  auth, people, academics, assessments, leave, feedback
  services/               people.py account transactions; imports.py workbook operations
  tests/                  permissions, workflows, demo/setup tests
  management/commands/    seed_demo.py (Django command discovery)
  migrations/             all 41 original numbered files plus package initializer
  templates/portal/       one base, shared partials and actual feature screens
  static/portal/          css, js, images, fonts and minimal licensed vendor bundles
scripts/                  runtime-path preparation and verification tools
docs/                     architecture, implementation plan, assets, migration manifest
var/                      ignored generated runtime data, created as needed
```

Python modules, templates, scripts and directories use `snake_case`; classes use `PascalCase`; URL paths use readable resource nouns and named URLs. Historical model/field/table names, migration identifiers and old route names intentionally remain compatible. No empty feature packages, generic CRUD framework, new frontend stack, or app-per-role split was introduced. Required `__init__.py` files are Python package markers, not speculative scaffolding.

## Boundaries and behavior

- Role values remain administrator `1`, faculty `2`, student `3`. Explicit decorators protect every role-specific endpoint, including uploads, aliases and the retained roster query. Record ownership still applies. Portal roles do not automatically grant Django admin access.
- Views bind forms, check access and render/redirect. `services/people.py` validates account and profile together and saves atomically. Own-profile identity and academic assignment fields remain protected; password changes preserve the current session.
- `services/imports.py` shares openpyxl parsing and atomic account/marks imports, with 5 MiB uploaded/50 MiB expanded limits, 64 columns, 1,000 records, required/unique headers and clear row errors. Invalid rows roll back the entire workbook.
- Academic forms validate dates and subject assignment. Scores enforce finite configured bounds; there is no new grade calculation. Faculty lists and writes are restricted to assigned subjects, students see their own results, and imports enforce department membership.
- Leave and feedback share role-scoped helpers. Mutations retain POST/CSRF requirements. Legacy JSON endpoints use Django JSON responses without an otherwise-unused REST framework dependency.
- One namespaced layout provides RNSIT navy/orange, local Source Sans Pro, responsive navigation, focus/skip links, compact two-column forms, keyboard-accessible import tabs, and destructive-action confirmation. Address fields retain their prior single-line behavior. No external fonts/images are needed to view the supported pages.

## Database continuity and recovery

The importable app package is now `portal`, but `PortalConfig.label`, `AUTH_USER_MODEL`, historical migration references and database table prefixes remain `student_management_app`. All 41 migration sources match `migration_manifest.json`; there are no new schema migrations. Original record IDs, relationships, password hashes, content types, permissions and applied migration identities were fingerprinted and compared.

Before refactoring, SQLite's backup API captured a consistent recovery database and record/schema manifest in ignored `var/refactor_baseline`. `scripts/check_preservation.py` checks that local baseline; it intentionally ignores `last_login` changes caused by verification. It is not required for a new checkout.

The setup helper consistently copies an existing root `db.local.sqlite3` into `var/db.local.sqlite3`, with the old server stopped, and retains the original. A local marker detects subsequent changes to the original; ambiguous copies require an explicit `RNS_DEMO_DATABASE`. Repeated setup uses the selected database and never resets it. A package-path change can invalidate old login sessions; accounts and passwords are unchanged.

To roll code back, revert the relevant checkpoint with normal Git history. Do not reset migrations or overwrite the live database. If runtime paths must be reversed, stop the server and explicitly select the intended consistent database copy before restarting.

## Retention and removal ledger

| Previous material | Current location or removal reason |
| --- | --- |
| `student_management_system` and nested launcher/settings | `config`; one entry point and settings file |
| `student_management_app` Python package | `portal`, retaining the old Django database label |
| `HodViews.py`, `StaffViews.py`, `StudentViews.py`, root views | Six feature modules with explicit role checks; duplicated shadowed definitions removed |
| Role-specific forms/layouts, duplicate GET/filter screens | Shared forms/templates, one profile view, combined filtered resource lists; superseded templates removed after a reference-closure audit |
| `EditResultView`, empty `EditResultViewClass.py`, comment-only `trial_api.py` | Removed unreachable/superseded experiments; none was an attendance/notification dependency |
| `serializers.py`, DRF, pandas/numpy and historical deployment packages | Native forms/JSON and openpyxl replace their actual consumers; Django/openpyxl provide the runtime; Playwright and Ruff share the same requirements file for verification |
| Root collected `static/`, app theme demos and unused plugins | Duplicate/generated files and unreferenced assets removed; original Django admin static is supplied by installed Django |
| Low-resolution logo/campus images | Replaced previously by sourced higher-resolution originals; unused thumbnails removed |
| Root pass/layout notes and duplicate setup helpers | Durable details transferred into README, this document and asset sources; obsolete commands removed |
| Detailed approved plan/proposal | Full plan retained at `docs/implementation_plan.md`; final structure and decisions replace the proposal here |
| Generated databases/workbooks/logs/screenshots | Ignored `var`; legacy database retained as recovery material, not committed |

The source static footprint changed from **4,209 files / 140.2 MiB to 32 files / 5.0 MiB**. Runtime libraries were not upgraded. See [asset sources and licenses](asset_sources.md). File-count reductions include large duplicate vendor bundles, rather than thousands of deleted application features.

### Explicitly retained incomplete work

| Material | Retained location/status |
| --- | --- |
| Attendance models and data | `portal/models.py`: `Attendance`, `AttendanceReport`; their migration history/tables remain |
| Attendance capture/update screens | `portal/templates/portal/attendance/staff_take_attendance.html`, `staff_update_attendance.html` |
| Classroom roster handler | `portal/views/people.py:get_students`, faculty-scoped; legacy route retained |
| Notification models/data | `portal/models.py`: `NotificationStudent`, `NotificationStaff`; original history/tables remain |
| Notification screen fragment | `portal/templates/portal/notifications/notification_template.html` |
| Required shared browser dependencies | Namespaced jQuery, Bootstrap, AdminLTE CSS, Font Awesome and local fonts |

These screens were already incomplete. Some attendance template URL references have no implemented endpoint, and the notification fragment references AdminLTE widgets without an implemented notification service. Their source is retained for later work; no new navigation/routes falsely advertise them as working. No empty attendance/notification Python modules were created.

## Route map and compatibility

Supported navigation/forms use the `portal:` namespace and resource paths in `portal/urls.py`; business routes have unique names. The existing unnamespaced paths remain direct adapters, including POST requests, so bookmarks/forms are not broken by redirecting a body. The following inventory records ownership and response category. The URL module and view decorators are the executable source of truth.

| Resource family | Canonical paths | Caller / access | Response |
| --- | --- | --- | --- |
| Account | `accounts/login/`, `accounts/logout/`, `home/`, `profile/edit/` | Public login; authenticated own profile/logout | HTML, protected POST, redirect |
| People | `students/`, `faculty/`, `administrators/` and create/edit/delete/import actions | Administrator directory navigation/forms | HTML; atomic writes/imports; confirmation before delete |
| Academic setup | `departments/`, `subjects/`, `academic-years/` | Administrator navigation/forms | Filtered HTML lists and forms |
| Assessments | `assessments/new/`, `assessments/schedule/`, `assessments/results/`, `assessments/import/` | Faculty navigation, assigned-subject actions | HTML and protected imports |
| Student results | `my/results/`, `my/schedule/` | Student navigation | Own results / department schedule HTML |
| Leave | `leave/students/`, `leave/faculty/`, apply and approve/reject actions | Own student/faculty forms; administrator review | HTML and protected POST decisions |
| Feedback | `feedback/students/`, `feedback/faculty/`, submit/reply actions | Own student/faculty forms; administrator review | HTML and protected POST replies |

### Preserved legacy adapters

Access: A = administrator, F = faculty, S = student, signed in = authenticated own account, public = login. Old role home pages now show the same supported profile instead of blank legacy landing screens. Upload/save handlers call the shared form/service workflows; their request bodies are not redirected to another endpoint.

| Legacy path / name | Feature handler | Access | Compatibility |
| --- | --- | --- | --- |
| `` / `show_login` | `auth.show_login` | public | same shared workflow |
| `get_user_details` / `getuserdetails` | `auth.user_details` | signed in | same shared workflow |
| `logout_user` / `logout_user` | `auth.logout_user` | signed in | same shared workflow |
| `doLogin` / `do_login` | `auth.login_submit` | public | same shared workflow |
| `admin_home` / `hod_profile_legacy_4` | `people.hod_profile` | A | same shared workflow |
| `student_home` / `student_profile_legacy_5` | `people.student_profile` | S | same shared workflow |
| `add_admin` / `add_admin` | `people.add_admin` | A | same shared workflow |
| `add_staff` / `add_staff` | `people.add_staff` | A | same shared workflow |
| `add_course` / `add_course` | `academics.add_course` | A | same shared workflow |
| `add_student` / `add_student` | `people.add_student` | A | same shared workflow |
| `add_subject` / `add_subject` | `academics.add_subject` | A | same shared workflow |
| `manage_admin` / `manage_admin` | `people.manage_admin` | A | same shared workflow |
| `manage_course` / `manage_course` | `academics.manage_course` | A | same shared workflow |
| `delete_course` / `delete_course` | `academics.delete_course` | A | POST adapter; original profile/record ID |
| `delete_course_confirm/<str:course_id>/` / `delete_course_confirm` | `academics.delete_course_confirm` | A | same shared workflow |
| `hod_profile` / `hod_profile` | `people.hod_profile` | A | same shared workflow |
| `edit_hod_profile_form` / `edit_hod_profile_form` | `people.edit_hod_profile_form` | A | same shared workflow |
| `hod_edit_profile` / `hod_edit_profile` | `people.hod_edit_profile` | A | same shared workflow |
| `delete_staff` / `delete_staff` | `people.delete_staff` | A | POST adapter; original profile/record ID |
| `delete_staff_confirm/<str:staff_id>` / `delete_staff_confirm` | `people.delete_staff_confirm` | A | same shared workflow |
| `delete_student` / `delete_student` | `people.delete_student` | A | POST adapter; original profile/record ID |
| `delete_student_confirm/<str:student_id>` / `delete_student_confirm` | `people.delete_student_confirm` | A | same shared workflow |
| `delete_subject` / `delete_subject` | `academics.delete_subject` | A | POST adapter; original profile/record ID |
| `delete_subject_confirm/<str:subject_id>` / `delete_subject_confirm` | `academics.delete_subject_confirm` | A | same shared workflow |
| `delete_session` / `delete_session` | `academics.delete_session` | A | POST adapter; original profile/record ID |
| `delete_session_confirm/<str:session_id>` / `delete_session_confirm` | `academics.delete_session_confirm` | A | same shared workflow |
| `delete_admin` / `delete_admin_hod` | `people.delete_admin_hod` | A | POST adapter; original profile/record ID |
| `delete_admin_confirm/<str:admin_id>` / `delete_admin_hod_confirm` | `people.delete_admin_hod_confirm` | A | same shared workflow |
| `edit_subject/<str:subject_id>` / `edit_subject` | `academics.edit_subject` | A | same shared workflow |
| `edit_course/<str:course_id>` / `edit_course` | `academics.edit_course` | A | same shared workflow |
| `add_session` / `add_session` | `academics.add_session` | A | same shared workflow |
| `manage_session` / `manage_session` | `academics.manage_session` | A | same shared workflow |
| `staff_home` / `staff_profile_legacy_32` | `people.staff_profile` | F | same shared workflow |
| `get_students` / `get_students` | `people.get_students` | F | roster JSON; deferred attendance consumer |
| `staff_view_test_details` / `staff_view_test_details` | `assessments.staff_view_test_details` | F | same shared workflow |
| `staff_apply_leave_save` / `staff_apply_leave_save` | `leave.staff_apply_leave_save` | F | same shared workflow |
| `staff_apply_leave` / `staff_apply_leave` | `leave.staff_apply_leave` | F | same shared workflow |
| `staff_feedback` / `staff_feedback` | `feedback.staff_feedback` | F | same shared workflow |
| `staff_send_feedback_save` / `staff_send_feedback_save` | `feedback.staff_send_feedback_save` | F | same shared workflow |
| `staff_profile` / `staff_profile` | `people.staff_profile` | F | same shared workflow |
| `staff_profile_save` / `staff_profile_save` | `people.staff_profile_save` | F | same shared workflow |
| `staff_edit_profile` / `staff_edit_profile` | `people.staff_edit_profile` | F | same shared workflow |
| `replyto_staff_feedback` / `replyto_staff_feedback` | `feedback.replyto_staff_feedback` | A | same shared workflow |
| `replyto_student_feedback` / `replyto_student_feedback` | `feedback.replyto_student_feedback` | A | same shared workflow |
| `student_feedback_reply_msg` / `student_feedback_reply_msg` | `feedback.student_feedback_reply_msg` | A | protected POST reply response |
| `staff_feedback_reply_msg` / `staff_feedback_reply_msg` | `feedback.staff_feedback_reply_msg` | A | protected POST reply response |
| `student_view_results` / `student_view_results` | `assessments.student_view_results` | S | same shared workflow |
| `student_apply_leave` / `student_apply_leave` | `leave.student_apply_leave` | S | same shared workflow |
| `student_apply_leave_save` / `student_apply_leave_save` | `leave.student_apply_leave_save` | S | same shared workflow |
| `student_feedback` / `student_feedback` | `feedback.student_feedback` | S | same shared workflow |
| `student_send_feedback_save` / `student_send_feedback_save` | `feedback.student_send_feedback_save` | S | same shared workflow |
| `student_profile` / `student_profile` | `people.student_profile` | S | same shared workflow |
| `student_edit_profile` / `student_edit_profile` | `people.student_edit_profile` | S | same shared workflow |
| `student_edit_profile_save` / `edit_student_profile_save` | `people.student_profile_save` | S | same shared workflow |
| `student_profile_save` / `student_profile_save` | `people.student_profile_save` | S | same shared workflow |
| `cie_schedule` / `cie_schedule` | `assessments.cie_schedule` | S | same shared workflow |
| `add_student_form_save` / `add_student_form_save` | `people.add_student_form_save` | A | same shared workflow |
| `add_staff_form_save` / `add_staff_form_save` | `people.add_staff_form_save` | A | same shared workflow |
| `add_admin_form_save` / `add_admin_form_save` | `people.add_admin_form_save` | A | same shared workflow |
| `add_course_form_api` / `add_course_form_api` | `academics.add_course_form_api` | A | JSON response adapter |
| `add_subject_form_save` / `add_subject_form_save` | `academics.add_subject_form_save` | A | same shared workflow |
| `add_session_form_api` / `add_session_form_api` | `academics.add_session_form_api` | A | JSON response adapter |
| `courses/<int:course_id>/update/` / `update-course` | `academics.update_course` | A | JSON response adapter |
| `edittestdetails/<int:testdetails_id>/update/` / `edit_testdetails_legacy_63` | `assessments.edit_testdetails` | F | same shared workflow |
| `edit_testdetails_form` / `edit_testdetails_form` | `assessments.edit_testdetails_form` | F | same shared workflow |
| `edit_admin/<str:admin_id>/` / `edit_admin` | `people.edit_admin` | A | same shared workflow |
| `edit_admin_save/` / `edit_admin_save` | `people.edit_admin_form` | A | same shared workflow |
| `edit_staff/<str:staff_id>` / `edit_staff` | `people.edit_staff` | A | same shared workflow |
| `edit_staff_save` / `edit_staff_save` | `people.edit_staff_form` | A | same shared workflow |
| `edit_student/<str:student_id>` / `edit_student` | `people.edit_student` | A | same shared workflow |
| `edit_student_save` / `edit_student_save` | `people.edit_student_form` | A | same shared workflow |
| `edit_subject_save` / `edit_subject_save` | `academics.edit_subject_form` | A | same shared workflow |
| `edit_session/<int:session_year_id>/` / `edit_session` | `academics.edit_session` | A | same shared workflow |
| `student_leave_status` / `student_leave_status` | `leave.student_leave_status` | A | same shared workflow |
| `staff_leave_status` / `staff_leave_status` | `leave.staff_leave_status` | A | same shared workflow |
| `approve_student_leave/<str:leave_id>` / `approve_student_leave` | `leave.approve_student_leave` | A | same shared workflow |
| `disapprove_student_leave/<str:leave_id>` / `disapprove_student_leave` | `leave.disapprove_student_leave` | A | same shared workflow |
| `approve_staff_leave/<str:leave_id>` / `approve_staff_leave` | `leave.approve_staff_leave` | A | same shared workflow |
| `disapprove_staff_leave/<str:leave_id>` / `disapprove_staff_leave` | `leave.disapprove_staff_leave` | A | same shared workflow |
| `manage_subject` / `manage_subject` | `academics.manage_subject` | A | same shared workflow |
| `get_subjects_list` / `get_subjects_list` | `academics.get_subjects_list` | A | same shared workflow |
| `manage_students` / `manage_students` | `people.manage_students` | A | same shared workflow |
| `get_students_list` / `get_students_list` | `people.get_students_list` | A | same shared workflow |
| `manage_staff` / `manage_staff` | `people.manage_staff` | A | same shared workflow |
| `get_staff_list` / `get_staff_list` | `people.get_staff_list` | A | same shared workflow |
| `get_test_details` / `get_test_details` | `assessments.get_test_details` | F | same shared workflow |
| `edit_testscores/<int:testscores_id>/` / `edit_testscores` | `assessments.edit_testscores` | F | same shared workflow |
| `filter_for_edit_results` / `filter_for_edit_results` | `assessments.filter_for_edit_results` | F | same shared workflow |
| `staff_manage_testscore` / `staff_manage_testscore` | `assessments.staff_manage_testscore` | F | same shared workflow |
| `edit_testdetails/<int:testdetails_id>/` / `edit_testdetails` | `assessments.edit_testdetails` | F | same shared workflow |
| `add_testdetails_form_save` / `add_testdetails_form_save` | `assessments.add_testdetails_form_save` | F | same shared workflow |
| `excel_dump_view` / `excel_dump_view` | `assessments.excel_dump_view` | F | same shared workflow |
| `add_results` / `add_results` | `assessments.add_results` | F | same shared workflow |
| `add_staff_excel_dump` / `add_staff_excel_dump_view` | `people.add_staff_excel_dump_view` | A | same shared workflow |
| `add_student_excel_dump` / `add_student_excel_dump_view` | `people.add_student_excel_dump_view` | A | same shared workflow |

## Checkpoints and verification

| Phase | Commit | Result |
| --- | --- | --- |
| 0 | `926654a` | Recovery/data and migration baseline |
| 1 | `9ba34ee` | Module-independent role permissions |
| 2 | `b79c471` | Six feature view modules and focused test modules |
| 3A | `8e2de07` | Validated account/profile forms and atomic writes |
| 3C | `6b69efe` | Shared bounded atomic Excel operations |
| 3B/3D | `cc1b7a0` | Academic forms, shared leave/feedback workflows |
| 5 | `ff369c1` | Package rename with stable database identities |
| 4 | `6fdd64b` | Canonical routes and namespaced shared templates |
| 6 | `13764fa` | Isolated duplicate/unused asset removal |
| 7 | `c3b3780` | Lean setup, generated paths and source-only verifier |
| 9 | `fb1f8b5` | Shared workflows, source formatting and expanded regression coverage |
| 9 | `8b50ab9` | Exact legacy delete responses and final verification tools |
| 8 | Final documentation checkpoint | Consolidated architecture, setup, asset ledger and retained plan |

Validation includes 31 Django regression tests; migration-source/data/schema/identity comparison; no pending model changes; Ruff unused/undefined-symbol checks; fresh Windows source-only setup repeated twice; all three role logins; 26 retained runtime assets fetched over HTTP; and Chrome desktop/mobile checks across role profiles, forms, import tabs, lists, navigation and deletion cancellation. Browser screenshots remain ignored. Bash syntax was checked, but Linux/macOS execution was not tested. Final work is committed locally; no remote push is part of this cleanup.

The fresh verifier uses its own environment, database and source copy. The existing-data verifier uses the original recovery fingerprints. Test workflows create their own test database, so manual/import/results/leave/reply round trips do not alter the local demo's academic records. The UI verifier deliberately cancels deletion. Complete Chrome workflows were also verified against a disposable database copy: manual student creation, student/faculty imports, marks import/edit with student visibility, leave approval, and feedback modal/AJAX reply. No JavaScript errors occurred, and the original database fingerprint remained unchanged.

Remaining scope is deliberate: incomplete attendance/notification workflows, production configuration and dependency upgrades, email password reset, and academic-year-aware grade history. No claim is made that those features were completed by reorganizing their files. Hosting configuration was subsequently repaired as recorded below.

## Follow-up local cleanup

At the user's request, dependency declarations are unified into `requirements.txt`; the development-only file is removed. Setup now uses uv from PATH instead of creating a second `.bootstrap` environment. The active `.venv` and its `.python` runtime remain required. `scripts/clean_empty_dirs.py` removes empty project directories recursively while excluding live environments, Git/runtime data, and links. Local obsolete environments and generated caches are removed separately after verifying no process uses them. The original database and recovery data remain intact.


## Hosting repair and container verification

The dependency audit at `docs/dependency_audit.md` identified missing hosted behavior despite passing local tests. Configuration now reads the existing `DATABASE_URL`, supports PostgreSQL via psycopg2-binary and MySQL via PyMySQL with RSA authentication dependencies, and keeps the local SQLite path only as a local default/explicit override. MySQL uses the original adapter behavior only when selected. No deployed database is migrated, reset or seeded automatically.

Render's supplied hostname is added to the allowed hosts without a wildcard. Render and `RNS_ENV=production` require a private environment secret and explicit database configuration; debug/demo defaults are disabled. Secure cookies and proxy HTTPS handling are enabled. Local demo preparation refuses an ambient hosted database URL so setup cannot accidentally migrate or seed it.

WhiteNoise serves the existing source assets using Django finders, which is sufficient for this small portal and works with the existing pip-only Render build. Optional collected/compressed copies remain supported. `.python-version` selects the Python 3.11 series; the Render logs confirm a pre-existing `PYTHON_VERSION=3.11.1` override.

The Dockerfile uses Python 3.11 slim, installs the same unified requirements, runs Gunicorn as a non-root user, and honors PORT. `.dockerignore` excludes environments, secrets, caches, Git history and local runtime/database artifacts. The native Render service can continue unchanged; a Docker service can use the same application entry point later.

`scripts/check_container.sh` is the reusable Linux/WSL check: it builds the actual image, uses an isolated temporary PostgreSQL service, runs all 40 tests and full migrations, and verifies production-mode host handling, 26 static asset responses and all three HTTPS/CSRF role logins. Only its own synthetic database is seeded; the real database is never accessed. Its containers, data and network are removed on exit. This is deliberately one focused script rather than a permanent Compose stack for the application.

The pre-fix Linux probe and one-off patch generators were removed from Jukebox after their findings/reusable replacement were transferred here. Only portal-owned temporary files were removed; Jukebox's separate project was not modified.
