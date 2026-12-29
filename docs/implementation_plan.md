# RNSIT repository cleanup: implementation plan

Status: approved and implemented in staged local commits. Final structure and verification: [architecture.md](architecture.md).
Date: 29 December 2026.

Follow-up decision: the user subsequently requested one unified `requirements.txt` and removal of the separate bootstrap environment. The dependency list and setup now follow that decision; setup requires uv on PATH. See README and architecture.md.
Baseline: commit `5d4cecd`, following the completed portal fixes, UI refresh, demo setup and generated-file cleanup. The baseline has 26 passing Django tests.

## 1. Scope and fixed decisions

The goal is a smaller, clearer, maintainable repository with the same supported RNSIT workflows. This is a staged refactor, not a replacement application.

Preserve:

- The entire existing migration history: all 41 numbered migration files, their names, contents and dependency graph. No deletion, squashing, renumbering or new initial migration.
- Existing database records, primary keys, relationships, passwords, permissions and user role values.
- Attendance and notification models, tables, screens, partial handlers and their required assets, even when unfinished or not currently navigable. Keep their current availability; do not silently activate or complete them.
- Current RNSIT branding, Source Sans Pro typography, colors, compact forms and supported user experience.
- Administrator, faculty and student workflows; one-command demo setup and safe repeated seeding.
- Necessary third-party licenses and image/font attribution.

Approved cleanup:

- Consolidate duplicated handlers, form logic, templates and routes.
- Remove proven-obsolete experiments, empty modules, unused imports, debug prints and superseded artifacts, except the explicitly retained features above.
- Audit and remove redundant vendor assets and dependency packages only after checking every retained consumer.
- Organize source, tests, scripts, documentation and generated output according to their actual responsibilities.

No additional frontend framework, separate app per role, generic CRUD framework, repository abstraction, speculative API package, or empty directory scaffolding. Keep one Django app. Create a directory only when a real retained file will populate it.

Out of scope: completing attendance/notifications, adding new product features, changing grading rules or academic history design, model/table/field renames, framework upgrades, production deployment, Git history rewriting, and pushing changes remotely. Separately identified work can be documented without being added to this refactor.

## 2. Final organization and responsibilities

```text
repository/
  README.md
  manage.py
  requirements.txt
  setup_demo.ps1
  setup_demo.sh
  config/
    settings.py
    urls.py
    asgi.py
    wsgi.py
  portal/
    apps.py
    admin.py
    models.py
    forms.py
    backends.py
    permissions.py
    urls.py
    views/
      auth.py
      people.py
      academics.py
      assessments.py
      leave.py
      feedback.py
    services/
      people.py
      imports.py
    tests/
      test_permissions.py
      test_workflows.py
      test_demo.py
    management/commands/seed_demo.py
    migrations/                    # full original history
    templates/portal/
      base.html
      shared/
      auth/
      people/
      academics/
      assessments/
      leave/
      feedback/
      attendance/                  # existing retained screens
      notifications/               # existing retained screens
    static/portal/
      css/
      js/
      images/
      fonts/
      vendor/
  scripts/                         # existing verification tools
  docs/                            # durable architecture and asset documentation
  var/                             # generated/ignored; created only when needed
```

Required Python package initializer files are omitted above. The namespaced `templates/portal` and `static/portal` layers serve Django's lookup conventions. `management/commands` is Django's command-discovery location. These are purposeful framework boundaries.

- Configuration wires Django; it does not contain business handlers.
- Views handle requests, access checks, form binding, rendering and redirects.
- `services/people.py` owns repeated atomic account/profile operations.
- `services/imports.py` owns shared spreadsheet reading and coordinated imports, with explicit rules for students, faculty and marks.
- Models and forms remain single files at their current scale. No premature package-per-model organization.
- Tests are grouped around actual responsibilities, not a file per function.
- Verification scripts stay directly in `scripts/`; do not add another nesting level.
- Setup, credentials and the short walkthrough belong in README. Architecture and asset ownership belong in docs; remove obsolete pass narration only after useful information is transferred.

If a retained partial feature needs a separate module during implementation, add it only for actual existing code. Do not invent an empty attendance/notification view module to match this diagram.

## 3. Change discipline and evidence

Work from a clean local refactor branch based on the committed baseline. Keep code changes local unless publishing is explicitly requested.

Each commit should do one identifiable job. Separate mechanical package/file moves, behavioral consolidation, and bulk asset deletion. Larger phases below are intentionally split into several feature commits. Run appropriate checks before each commit; keep every committed checkpoint runnable.

For each file marked for removal, record one of: exact duplicate, superseded with mapped replacement, proven unreachable experiment, or generated output. Include the reference check performed. A filename or lack of navigation is not proof of dead code. Explicit attendance/notification retention overrides ordinary unused-code cleanup.

Keep three simple pieces of evidence in the architecture document during the work:

1. A retention/removal ledger, including current-to-target paths for deferred features.
2. A route map with current path/name, caller, role, target handler, response type and compatibility action.
3. A phase checklist with checks run and commit identifiers.

Do not build a separate tracking application or create many process documents for these records.

## 4. Phase 0: establish a recovery and behavior baseline

Purpose: ensure that subsequent cleanup can be checked and reversed.

Tasks:

- Confirm the working tree and committed baseline; record supported runtime and setup commands.
- Inventory every active route and handler, template includes, static references, management command, setup entry point and dependency consumer.
- Trace experimental files and the suspected duplicate handlers before removal. The earlier inventory found duplicate `manage_staff` and `add_course_form_api` definitions; establish which implementations currently execute.
- Record migration filenames, content hashes and graph leaf nodes. Record schema/table names, content types, permission rows and representative foreign-key relationships.
- Make a consistent SQLite backup using SQLite's backup API, or stop writes before a file copy. Keep the backup ignored and outside cleanup targets. Do not copy a live database casually.
- Record existing-data checks: record counts, representative IDs, user password hashes, changed marks, leave decisions and feedback replies. Do not print credentials or hashes into reports.
- Capture desktop/mobile baseline screenshots and the current asset request list.
- Inventory retained attendance/notification files, models, partial handlers and required vendor assets. Record existing limitations without trying to fix them.
- Run the existing Django checks/tests and source-only setup verification. Note that the current setup verifier checks Python/templates but omits static assets; the final fresh-checkout check must include real asset serving.

Validation: 26 baseline tests pass; backups are readable; migration/schema manifests are captured; the active workflow and deferred-feature maps are complete enough to guide deletion.

Suggested commit: `test: capture refactor compatibility baseline` when adding reusable assertions. No need to commit generated backups or screenshots from every run.

## 5. Phase 1: make authorization independent of module names

Dependency: Phase 0.

Purpose: safely enable moving views. Current middleware compares `view_func.__module__` with `HodViews`, `StaffViews` and `StudentViews`; a blind move would break or weaken access control.

Tasks:

- Add explicit, readable role checks in `permissions.py`, using the existing role values `1`, `2`, and `3`.
- Apply checks to all route targets, including JSON handlers, uploads, aliases, read-only data endpoints and retained partial attendance handlers.
- Retain record-level restrictions: faculty may modify assigned subjects only; students may access their own records; administrator actions retain their intended scope.
- Retain authentication-backend inactive-account checks, password hashing, CSRF protection and POST-only mutations.
- Remove the module-name role switch only after the endpoint coverage matrix is complete. Keep any genuinely necessary generic login handling, or replace it with standard decorators; do not keep redundant middleware for appearance.
- Separate portal administrators/faculty from Django's `is_staff` and `is_superuser` flags. Do not widen Django admin access incidentally.

Validation: positive and negative tests for every role boundary; unauthenticated access; unassigned/missing records; inactive accounts; uploads; CSRF and mutation methods. Changing a view's module must no longer change authorization behavior.

Suggested commit: `refactor: make portal permissions explicit`.

## 6. Phase 2: split view responsibilities and organize tests

Dependency: Phase 1.

Purpose: reduce the large role-based modules without simultaneously changing their behavior.

Tasks:

- Create the six feature modules under the current application package first. Keep its current package name temporarily.
- Move login/logout to `views/auth.py`; people/profiles to `people.py`; department/subject/year setup to `academics.py`; schedules/results to `assessments.py`; leave and feedback to their corresponding modules.
- Preserve retained attendance/notification code with an explicit ownership/path mapping. Do not drop an existing endpoint such as a classroom roster query because its associated attendance screen is unfinished.
- Replace wildcard imports and ambiguous re-exports with explicit imports.
- Preserve existing URLs while moving handlers. Use short-lived compatibility exports only where necessary; remove them after all callers have migrated.
- Resolve shadowed function definitions by comparing the actual effective implementation and callers. Removing a duplicate must not silently select the earlier overridden behavior.
- Split the existing tests into permissions, workflow and demo modules. Share setup helpers only where duplication actually occurs. Do not delete a behavioral assertion just because it references an old implementation path.

Validation: existing endpoint responses and permissions remain equivalent; full Django suite passes after the extraction; no new circular imports; route resolution and management-command discovery still work.

Suggested commits: one extraction per feature, plus a separate test-organization commit where appropriate. Example: `refactor: extract academic views`.

## 7. Phase 3: consolidate forms, transactions and workbook operations

Dependency: Phase 2.

Purpose: remove repeated implementations, not just redistribute them.

### 3A. People and profiles

- Use shared Django forms for common account inputs and explicit role/profile fields.
- Consolidate matching create/edit pages and handlers. Bind GET and POST through one logical resource view where practical.
- Centralize account-plus-profile creation/update in `services/people.py` with proper transaction boundaries.
- Preserve role-specific validation, read-only fields, password handling and session behavior. Faculty must not gain permission to edit unrelated users; student identity must come from the session.
- Normalize optional values consistently; retain existing database field semantics until a separate schema change is approved.

Suggested commit: `refactor: consolidate people forms and account writes`.

### 3B. Academics and assessments

- Consolidate department, subject and academic-year create/update flows while preserving their actual data semantics.
- Keep schedules and result validation together; maintain configurable score limits, finite-number checks and attendance bounds.
- Maintain subject ownership on lookups as well as writes.
- Keep display terminology accurate; do not invent weighted grades, recompute final scores or change academic policy as part of cleanup.

Suggested commit: `refactor: consolidate academic and assessment workflows` (split again if the diff is substantial).

### 3C. Spreadsheet operations

- Introduce explicit student/faculty/marks import functions in `services/imports.py`, sharing only common workbook mechanics.
- Define expected headers, worksheet selection, blank-cell/date/number handling, duplicate behavior and useful row-level errors.
- Keep all-or-nothing writes unless an alternative is explicitly selected later; invalid rows must not leave partially created accounts or marks.
- Preserve upload permission checks and department/subject/student constraints. Reject malformed/missing/unsupported files and bound file/row processing rather than allowing unrestricted work.
- Use the same creation/validation rules for equivalent manual and import paths where those rules genuinely match.
- Keep generated sample workbooks synchronized with the actual import contracts and local IDs.
- The seed command may retain its coherent dataset definition; do not fragment it merely to make the management command look thin.

Suggested commit: `refactor: centralize validated workbook imports`.

### 3D. Leave and feedback

- Share repeated rendering/forms/helper logic while retaining student/faculty record ownership and administrator-only decisions/replies.
- Preserve POST/CSRF behavior, persisted status transitions and correct history display.
- Keep end-to-end coverage across applicant, administrator and applicant again.

Suggested commit: `refactor: consolidate leave and feedback workflows`.

Validation for Phase 3: compare manual/import results; missing/duplicate/invalid input; multi-row rollback; password update and session behavior; cross-role and ownership checks; profile, leave and feedback round trips. Existing happy-path tests alone are insufficient for consolidation.

## 8. Phase 4: simplify routing and normalize templates

Dependency: completed feature consolidations from Phase 3. This can proceed feature by feature rather than waiting for every consolidation.

Tasks:

- Add application routing and namespacing; leave top-level project routing as includes plus genuinely project-wide routes.
- Adopt consistent resource paths and trailing slashes, and descriptive names such as `portal:student_update`.
- Combine filter-page/result-page pairs where one list page with GET query parameters is sufficient. Check pagination/filter retention if currently supported; do not introduce unrelated list features.
- Resolve duplicate route names and paths using the Phase 0 caller map. Give temporary aliases unique names so reverse lookup is deterministic.
- Convert templates and scripts to named URLs. Existing GET links may redirect to canonical paths; old POST paths should call the proper handler directly so request bodies and CSRF behavior are preserved.
- Preserve existing response contracts until callers are audited. Browser forms currently using JSON endpoints can be converted deliberately; do not assume the same handler can change its response without checking consumers.
- Move active pages into namespaced, feature-based template folders. Use one shared base, navigation/messages and a small form-fields partial where reuse is real.
- Consolidate matching create/edit forms while preserving all posted names, hidden IDs, labels, validation messages, import-mode behavior and compact mobile/desktop layouts.
- Move retained attendance/notification screens and update their includes/static paths as needed. Keep unsupported navigation disabled; record known unresolved functionality as deferred rather than concealing or expanding it.
- Remove superseded layout/page copies only after active and deferred references have been accounted for.

Validation: all route reversals resolve; no duplicate names; legacy GET/POST compatibility is exercised; no redirect loops or lost submissions; keyboard navigation, visible errors, tabs and responsive forms remain usable. Baseline screenshots should show no unplanned redesign.

Suggested commits: route/template cleanup per feature, followed by removal of fully unused aliases/layout copies. Maintain necessary aliases through the transition, not indefinitely by default.

## 9. Phase 5: rename project/application packages without changing the database

Dependency: explicit permissions and stable feature organization.

### 5A. Configuration package

- Rename `student_management_system` to `config` and consolidate the supported local configuration into `config/settings.py`.
- Update `manage.py`, ASGI/WSGI entry points, settings imports, URL configuration, test commands, environment variable defaults, setup scripts, documentation and smoke-test source-copy lists together.
- Keep the root `manage.py` as the supported entry point; remove the nested duplicate after its callers have been checked.
- Define environment behavior clearly. SQLite/demo is the currently supported local configuration; do not inadvertently use a remote database from an inherited environment variable.
- Remove unnecessary import-time MySQL patching only after auditing any retained database-backend dependency.

Suggested commit: `refactor: centralize Django project configuration`.

### 5B. Application package

- Rename `student_management_app` to `portal`, updating application imports, command imports, tests/patch targets and settings paths atomically.
- Register an explicit AppConfig with `name = 'portal'` and `label = 'student_management_app'`.
- Keep `AUTH_USER_MODEL = 'student_management_app.CustomUser'`: this is an app-label reference, not an import path.
- Preserve all model class names, table names, PKs, role values, FK-to-username/subject-code relationships, content types and permission identities.
- Move every migration file intact to the new application package. Compare the manifest and graph; audit any serialized old import paths before removing compatibility shims.
- Rename the authentication backend class/module conventionally and update its configured path. Existing sessions store backend paths: explicitly test the transition, using a temporary compatibility path if needed or documenting a one-time re-login. Passwords must not be reset.

Validation: `makemigrations --check --dry-run` produces no unplanned migration; a fresh database applies the full original history; a baseline database copy reports the same applied graph and retains records/content types/permissions; authentication and all role flows work; no table is recreated under a new app prefix.

Suggested commit: `refactor: rename portal package while preserving app identity`.

Do not combine these moves with model or field renames. If an unexpected schema difference appears, stop and investigate rather than adding `--fake`, resetting the database or changing migration files to make the check pass.

## 10. Phase 6: consolidate assets and frontend code

Dependency: template/reference mapping is established; preserved deferred-feature references are included.

Tasks:

- Move authored CSS/JS/images/fonts into their type-specific directories under `portal/static/portal` and update template references.
- Consolidate accumulated CSS overrides into readable sections while preserving the current rendered design and responsive behavior.
- Keep the RNSIT high-resolution logo/campus photograph and their source attribution. Remove superseded variants only after reference checks.
- Build the vendor retention list from rendered pages, CSS font/image URLs, JavaScript dependencies and the retained attendance/notification screens. Do not delete a library solely because it is absent from today's main navigation.
- Preserve vendor license files and required relative directory relationships; do not rename upstream files arbitrarily.
- Audit unique root-static assets, move genuine source assets to their correct owner, and regenerate collected Django assets rather than committing copied output.
- Point `STATIC_ROOT` at ignored `var/static`. Preserve media separately; media files are not disposable collected assets.
- Reduce shared JavaScript duplication for labels, tabs, tables and confirmation handling without inventing a frontend component framework.
- Keep any UI-library removal separate and evidence-driven. Removing AdminLTE, jQuery or Bootstrap requires accounting for every live and retained consumer; a design-system rewrite is not a prerequisite.

Validation: collectstatic works from a clean checkout; no unexpected asset 404s or JavaScript errors; fonts, icons, images and modal dependencies resolve; desktop/mobile and keyboard flows remain correct; retained deferred screens keep required assets.

Suggested commits: authored-asset reorganization, CSS cleanup, then a separate vendor/collected-output removal commit. Large mechanical deletion counts must be explained as such.

## 11. Phase 7: rationalize dependencies and runtime/setup paths

Dependency: consumer audit and the associated code replacements are complete.

Tasks:

- Make `requirements.txt` the supported runtime source of truth. Keep the retained browser/dev tools in the same requirements file, following the user's simplification request.
- Consider replacing pandas-based simple row processing and sample generation with openpyxl, removing numpy/pandas only after equivalence checks. This is a targeted implementation choice, not an unconditional deletion.
- Remove DRF only if all remaining live and retained consumers have been eliminated or replaced with equivalent Django behavior. If a real JSON consumer remains, retain its contract/dependency and document why.
- Audit historical Heroku/database/deployment packages and `runtime.txt`; retire only configuration with no supported consumer. Keep a clear Python 3.11 requirement in setup/documentation.
- Rename setup scripts to the approved snake_case names and keep platform-specific implementations straightforward. Remove redundant old setup/start wrappers after all documentation and verification callers are updated. A short compatibility wrapper can remain temporarily if it serves a real caller.
- Ensure setup runs from paths containing spaces, without credentials or a pre-existing database/environment; retain non-start mode and configurable port behavior.
- Check `.gitignore` and line endings, especially LF shell scripts. Keep runtime directories and generated outputs out of commits.

### Moving generated output safely

- Generated workbooks, logs and verification images can be regenerated under `var/` when needed.
- Treat the existing SQLite database as user data. A path change must not make setup silently start an empty database while the original sits elsewhere.
- Respect an explicitly configured database path. When transitioning the old default path, use a consistent backup/copy with verification, preserving the original until the new path is confirmed.
- If both old and new default databases exist and differ, do not merge or overwrite automatically. Report the two resolved paths and require an explicit database choice before writing.
- Keep actual uploaded media and backups out of blanket cleanup operations.

Validation: supported runtime installs in an empty environment; imports and sample workbooks behave equivalently after dependency changes; setup is repeatable; existing edited data remains intact; final commands and filenames match README. Check Windows end to end; validate Unix shell syntax and test Linux/macOS behavior when those environments are available. Report untested platforms honestly.

Suggested commits: one dependency removal/replacement at a time, then setup/runtime path consolidation. Do not combine library-version upgrades with dependency removal.

## 12. Phase 8: finish documentation and remove remaining proven leftovers

Dependency: final names, setup and runtime behavior are stable.

Tasks:

- Update README with the final setup commands, supported prerequisites, demo credentials, actual seeded scenarios and sample-workbook usage.
- Consolidate the proposal, approved decisions, retention ledger and implementation outcomes into `docs/architecture.md`.
- Move image/font/vendor attribution to `docs/asset_sources.md`; keep useful upstream licenses with the assets.
- Transfer durable information from pass notes, then remove obsolete process narration and duplicate setup instructions.
- Document attendance/notification status and retained locations in the architecture document so they can be resumed later. They remain deferred, not deleted or advertised as complete.
- Remove verified empty/comment-only experiments and abandoned non-deferred code. Scan code, templates, scripts and docs for obsolete package names, filenames, route names and hard-coded machine paths. Retain only intentional compatibility references and historical migration labels.
- Keep only a small curated set of README screenshots if useful; generated screenshot directories remain ignored. Do not create an empty screenshots directory.
- Review the final diff and dependency list for accidental feature removal or unrelated behavior changes.

Suggested commit: `docs: document final repository structure and retained features`, with a separate cleanup commit if the remaining deletions are substantial.

## 13. Phase 9: final release verification and handoff

Run against the final committed tree rather than a developer working directory that contains extra files:

1. Fresh source-only setup: install, migrate the full history, seed, serve and authenticate all three roles; verify actual static assets over HTTP.
2. Existing-data transition: use a copy of the baseline database, apply the new configuration/code, and compare migration graph, schema identities, record relationships and representative edited values. No reset/fake migration.
3. Repeat setup/seeding: no duplicates, password resets, overwritten marks, changed approval decisions or unintended database selection.
4. Full functional tests: permissions, validation, ownership, CSRF/method restrictions, atomic imports, manual creation, results, approvals and replies. Preserve behavioral coverage even if test organization/count changes.
5. Browser flows: administrator creates/imports people; faculty imports/edits assigned marks; student sees results; leave and feedback round trips; compact desktop/mobile forms, keyboard handling and clear errors.
6. Deferred-feature retention: compare the attendance/notification inventory and confirm required code, tables, templates and assets remain. Preserve known unsupported behavior; do not falsely report those features as functional.
7. Repository checks: no unintended generated files, no duplicate route names or shadowed handlers, no stale imports or source references, and clean diff/working-tree status after the final commit.
8. Review the source/assets before-and-after footprint and removal ledger. Explain reductions by category rather than presenting a deletion count as proof of quality.

A small CI workflow can be added in a separate tooling commit if it will actually run these checks. It is not a reason to add unused scaffolding or claim untested operating systems are verified.

Handoff: final directory map, setup/walkthrough, retained-feature notes, compatibility decisions, validation results, known limitations and ordered commit history. No remote push unless requested.

## 14. Rollback and stop conditions

- Stop if a refactor unexpectedly changes schema, migration identity, role access, existing data, or retained-feature coverage.
- Revert the smallest code commit using a normal Git revert where appropriate; do not rewrite unrelated history or reset user changes.
- Restore data only from the verified backup and only to the intended resolved database path, with the server stopped or through a consistent database operation.
- Package moves should be independently reversible because app/database identities remain stable.
- For runtime path changes, keep the original database available until verification. Avoid a split situation where old and new servers write to different copies.
- Do not delete uncertain files, force migrations, broaden permissions, or weaken tests to achieve a green result. Keep the dependency/compatibility shim temporarily and document the remaining decision instead.

## 15. Completion criteria

The work is complete when the repository has the agreed modest structure; every retained module has an actual responsibility; the old migration history is intact; attendance and notifications are retained; working RNSIT flows and existing data remain correct; setup is reproducible; duplicate/dead non-deferred material is removed; and the final commit history is small-step, reviewable and locally verified.

This plan authorizes no database reset and makes no claim that attendance or notifications will be implemented during cleanup.
