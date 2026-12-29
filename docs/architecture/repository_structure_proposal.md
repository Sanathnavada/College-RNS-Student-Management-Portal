# Repository refactor plan

Status: approved direction. Structural implementation has not started; it will proceed in small, verified commits.
Updated: 29 December 2026.

Detailed execution plan: [repository_cleanup_implementation_plan.md](repository_cleanup_implementation_plan.md).

## Direction

Keep the existing Django application and RNSIT interface. Make the repository smaller, easier to understand, and easier to change. Use one Django app, ordinary Django forms and ORM queries, and a handful of modules organized by feature.

Do not introduce a frontend framework, separate applications for each role, generic repository classes, or several configuration layers. Create a shared helper only when there is genuinely repeated logic.

## Problems confirmed in the inventory

- `HodViews.py` contains 926 lines and 62 functions covering unrelated workflows. `manage_staff` and `add_course_form_api` are each defined twice.
- The project URL file contains 98 route declarations, including duplicate paths and names.
- Authorization currently depends on exact Python module names, so moving files can affect permissions.
- There are 75 templates, including old layouts, overlapping role screens and unfinished pages.
- Root `static/` contains 2,048 files whose content also exists in application static assets. Unique files still need checking before removal.
- Two `manage.py` files, experimental leftovers, overlapping setup entry points, historical dependencies, and root-level pass notes obscure the real application.

## Simple target structure

Python package directories include their required `__init__.py` files, omitted below for readability.

```text
rnsit-student-portal/
|-- README.md
|-- manage.py
|-- requirements.txt
|-- requirements-dev.txt          # optional browser/testing tools
|-- setup_demo.ps1
|-- setup_demo.sh
|-- .gitignore
|-- .gitattributes
|
|-- config/
|   |-- settings.py
|   |-- urls.py                   # top-level route includes
|   |-- asgi.py
|   `-- wsgi.py
|
|-- portal/
|   |-- apps.py
|   |-- admin.py
|   |-- models.py
|   |-- forms.py
|   |-- backends.py
|   |-- permissions.py
|   |-- services/
|   |   |-- people.py              # shared account/profile transactions
|   |   `-- imports.py             # explicit workbook operations
|   |-- urls.py
|   |
|   |-- views/
|   |   |-- auth.py
|   |   |-- people.py             # students, faculty, admins and profiles
|   |   |-- academics.py          # departments, subjects and academic years
|   |   |-- assessments.py        # schedules, marks and results
|   |   |-- leave.py
|   |   `-- feedback.py
|   |
|   |-- management/commands/seed_demo.py
|   |-- migrations/               # existing history preserved
|   |-- tests/
|   |   |-- test_permissions.py
|   |   |-- test_workflows.py
|   |   `-- test_demo.py
|   |-- templates/portal/
|   |   |-- base.html
|   |   |-- shared/
|   |   |-- auth/
|   |   |-- people/
|   |   |-- academics/
|   |   |-- assessments/
|   |   |-- leave/
|   |   |-- feedback/
|   |   |-- attendance/            # retained existing screens
|   |   `-- notifications/         # retained existing screens
|   `-- static/portal/
|       |-- css/
|       |-- js/
|       |-- images/
|       |-- fonts/
|       `-- vendor/
|
|-- scripts/                      # existing verification scripts
|-- docs/
|   |-- architecture.md
|   |-- asset_sources.md
|   `-- screenshots/              # only curated README images
`-- var/                          # ignored: DB, logs, generated Excel/images
```

The repository slug is a suggested local/project name, not a requirement to rename the GitHub repository. The product remains RNSIT-branded. The current 206-line models file and small forms file can stay as single modules.

`config/settings.py` is sufficient for this local demo. Add separate deployment settings only when a deployment actually needs them. The two platform setup scripts use the same requirements and Django commands; no additional bootstrap framework is needed.

## What to consolidate

1. **CRUD screens:** one create/edit form per entity where the fields and behavior match. Use GET to display and POST to validate/save, rather than separate page and `form_save` handlers.
2. **Lists and filters:** one list endpoint per entity, with GET query parameters for filtering. Eliminate separate filter-page/result-page pairs where one page does the job.
3. **Profiles:** share the common account form and layout; retain role-specific fields and permissions explicitly.
4. **Leave and feedback:** share presentation and repeated helpers across roles while retaining the correct student/faculty query boundaries.
5. **Imports:** centralize workbook reading, column validation, row errors and atomic writes. Keep student, faculty and marks rules explicit rather than building an abstract import engine.
6. **Templates:** one base layout, shared navigation/messages/form fragments, and feature-oriented page folders.
7. **Setup and documentation:** retain the two one-command platform entry points and the `seed_demo` command. Put installation, credentials and walkthrough in the README; keep only durable technical information in docs.

Shared operations belong in the two focused service modules only when they involve repeated transactional behavior or multiple related model writes. Straightforward view queries can remain in views. Do not add an abstraction merely to reduce a few similar lines.

## Explicit retention decisions

Preserve all 41 existing numbered migration files and their dependency graph. Do not squash, delete or reset migration history. Preserve attendance and notification models, tables, partial handlers, templates and required assets, including currently unused material; completion of those features is deferred. These exceptions override generic unused-code removal below.

## What to remove or reduce

- Shadowed duplicate functions and duplicate routes, after confirming which behavior callers use.
- Empty modules, comment-only experimental files, extensionless abandoned Python, and unreachable non-deferred templates after a reference check. Retained attendance/notification material is excluded.
- Old role-specific layout copies after every active page uses the shared layout.
- Duplicate collected static output, unused vendor packages, old demo artwork and unreferenced image variants. Preserve required vendor files, fonts, relative asset references and licenses.
- Wildcard imports, debug prints, unused imports and commented-out experiments.
- Redundant root setup wrappers, old pass notes and unused deployment configuration once references are updated.
- Unneeded dependencies. The checked-in workflows use pandas for simple Excel row reading/writing; direct openpyxl is a candidate replacement that would also remove numpy. Verify blank cells, dates, duplicates and transactions before switching.
- DRF is currently used by a few form-related JSON handlers. Prefer regular Django forms/responses for this server-rendered portal if the caller audit confirms those JSON contracts need not be maintained. Preserve any endpoint that has a real consumer; do not create a separate API package speculatively.

A lower file count or line count is an outcome, not the acceptance criterion. Avoid compressed code and oversized generic helpers.

## Naming conventions

- Python modules, functions, variables and script filenames: `snake_case`.
- Classes: singular `PascalCase`.
- Constants: `UPPER_SNAKE_CASE`.
- Templates: feature folder and purpose, such as `portal/people/student_form.html`.
- URL names: namespaced and descriptive, such as `portal:student_update`.
- URL paths: consistent resource paths and trailing slashes, such as `/students/42/edit/`.
- Vocabulary: administrator, faculty and student. Django's `is_staff` privilege flag remains distinct from the faculty role.
- Preserve upstream vendor names and Django migration filenames.

Replace `HodViews.py`, `StaffViews.py`, `EmailBackEnd.py`, `_template` suffixes and names such as `excel_dump_view` with descriptive conventional names.

## Implementation sequence

1. Preserve the current working behavior with the existing 26 tests and an existing-database backup/check.
2. Replace module-name-based authorization with explicit role checks; then split views and consolidate forms, routes and templates feature by feature.
3. Rename the configuration/application packages and organize assets, scripts and docs. Keep old route aliases where needed for compatibility.
4. Remove proven-unused code and dependencies, then verify the one-command setup from a source-only checkout and review the populated UI.

Keep the existing Django app label `student_management_app` when moving the import package to `portal`. Preserve `AUTH_USER_MODEL`, model/table identities and all migrations during this refactor. Database-facing renames such as `Courses` to `Department` should be reviewed separately rather than hidden inside file moves.

Each implementation step must remain runnable and be committed independently. Split larger steps by feature; keep unrelated visual changes out of structural commits.

## Definition of done

- A fresh checkout starts a populated demo through one documented command.
- Existing records and edited demo data survive the refactor and repeated seeding.
- Core workflows and cross-role restrictions pass automated tests.
- No duplicate route names, shadowed functions, missing static files or broken imports remain.
- Each active screen and workflow has an obvious home; generated files are ignored.
- The repository is smaller and simpler while the current RNSIT UI and supported workflows continue to work.

## Framework references

- Django project/application configuration: https://docs.djangoproject.com/en/4.1/ref/applications/
- Static source namespacing and collection: https://docs.djangoproject.com/en/4.1/howto/static-files/
- Splitting tests into a package: https://docs.djangoproject.com/en/4.1/topics/testing/overview/

These references match the current application version. A Django version upgrade can be planned separately from the structural refactor.
