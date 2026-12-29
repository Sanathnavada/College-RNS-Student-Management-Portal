# Refactor checkpoints

## Phase 0: recovery baseline

- Baseline: `5d4cecd`; working branch `refactor/repository-cleanup`.
- Consistent SQLite backup and data/schema fingerprints are ignored under `var/refactor_baseline`.
- `migration_manifest.json` records all 41 original migration sources; no migration changes are permitted.
- Attendance models, notification models, their templates, and the wired classroom-roster handler are retained. Their incomplete screens remain deferred and are not added to navigation.
- Protected deferred screens: `staff_take_attendance.html`, `staff_update_attendance.html`, `notification_template.html`; these will move with their required assets.
- Candidate removals: empty `EditResultViewClass.py`, comment-only `trial_api.py`, abandoned extensionless `EditResultView`; none are migration dependencies or attendance/notification implementations.
- Every subsequent checkpoint must remain runnable; no remote push is authorized.

## Phase 1

Explicit role decorators now protect business views independently of module locations; existing ownership, CSRF and inactive-account checks are retained. All 26 tests pass.

## Phase 2

Role modules have been extracted into six feature modules; shadowed definitions and duplicate routes are consolidated, while legacy route paths remain supported. Tests are grouped into permissions, workflows and demo initialization.

## Phase 3: imports

A shared openpyxl importer now validates headers, workbook sizes, row limits, ownership, scores and all-or-nothing writes. Sample generation and real-workbook tests no longer need pandas/numpy. The existing 26 tests pass.

## Phase 3: academics, leave and feedback

Academic forms now use Django validation; the three legacy JSON endpoints retain status/payload contracts without DRF. Leave and feedback use shared role-scoped helpers. Existing workflows and all 26 regression tests pass.

## Phase 5: project/app packages

Packages are now `config` and `portal`. The app label remains `student_management_app`; original migrations and model/table names are unchanged. Import-time MySQL patching and redundant login middleware are removed. Existing sessions may require one sign-in because the backend import path changed; passwords and accounts are preserved. The old default database path remains discoverable until the setup path migration is verified.

## Phase 4

Active navigation uses canonical resource routes and named URLs; legacy request paths remain adapters with unique names. People, academic and assessment lists now filter in place. Templates are namespaced and 29 superseded templates were removed after a reference-closure check. All attendance/notification templates remain. The removal ledger is reproducible from the previous commit; no migrations/models were removed.

## Phase 6

Assets: 4,209 files / 140.2 MiB -> 32 files / 5.0 MiB. The root collected copy, unused AdminLTE demos/plugins, and superseded low-resolution images were removed after auditing all retained template references. Runtime CSS, Bootstrap/jQuery, icons and fonts remain namespaced under `portal/static/portal`; upstream licenses and existing Source Sans license are retained. Attendance and notification templates use the same shared assets.

## Phase 7

Setup entry points use snake_case, one runtime requirements file and a separate developer requirements file. The runtime requires only Django and openpyxl. A consistent SQLite backup moves the legacy default into ignored `var`, preserves the original, detects ambiguous copies, and respects an explicit database override. Samples, collected assets, browser screenshots and logs now belong under `var`.
