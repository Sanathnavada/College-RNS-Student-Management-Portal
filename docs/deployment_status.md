# Hosted deployment verification - 29 December 2026

Application: https://collegemanagement.onrender.com

The old DATABASE_URL referenced a database hostname that no longer resolved. Render listed no PostgreSQL instance in the confirmed workspace. A replacement database was provisioned in Singapore without purchasing a plan or subscription.

## Important ownership/expiry status

This is a **temporary claimable Neon bootstrap**, not yet a permanent project owned by the user's connected account. The connected Neon app did not expose API tools to this Codex session, and the CLI had no authenticated profile. The official unattended provisioning path was used instead of claiming success against an inaccessible account.

- Project: `mute-waterfall-31826610`
- Branch: `br-tiny-hat-brwba4s8`
- Region: `aws-ap-southeast-1`
- Unclaimed expiry: **2027-01-01 09:28:26 UTC**
- Granted capability: PostgreSQL only. Django authentication is retained.
- No claim URL has been minted while the owner is away; transfer links are short-lived.
- Claiming rotates credentials. After accepting ownership, refresh Render's DATABASE_URL before considering the transfer complete.
- Private credentials/assertion are stored only under ignored `var/neon_claimable`; they are excluded from Git and Docker.

## Verification completed

- All original Django migrations applied to the initially empty database; no original migration was modified or squashed.
- Synthetic demo initialized: 3 departments, 6 faculty, 18 students, 9 subjects and 51 scores, with schedules, leave and feedback.
- Render DATABASE_URL updated by a single-key merge, preserving the secret key and other variables. The environment-change deployment reached live.
- Hosted login and CSS/JavaScript/logo/campus/font HTTP requests return 200.
- The real HTTPS/CSRF rejected-login probe completes normally instead of returning 500.
- Chrome successfully signs in as admin, faculty and student; desktop/mobile layouts, navigation, compact forms and import tabs pass without JavaScript errors.
- Live write-enabled browser checks pass: manual student creation/edit, student/faculty workbook imports, manual faculty/admin creation, department and academic-year create/edit, subject create/edit, schedule create/edit, marks import/edit, student result/schedule visibility, profile/password/session round trip, student/faculty leave approvals/rejections and feedback modal/AJAX replies, and cross-role access denial.
- Owned test accounts/academic records were removed. Initial smoke-only staff histories were removed with narrowly scoped synthetic-prefix filters. Final seeded student/faculty/subject/score counts match 18/6/9/51.
- Render exception-log scan after the new connection reported no OperationalError, ProgrammingError, Internal Server Error or Traceback entries.
- Existing local database/schema/content-type/permission fingerprints and 41-file migration manifest remain preserved.

- Linux Docker verification passed all 41 tests against disposable PostgreSQL, followed by production-mode Gunicorn, real asset and HTTPS/CSRF login checks.

## Reproduce

Read-only hosted smoke: `python scripts/check_live_site.py https://collegemanagement.onrender.com`.

Chrome layout checks: set RNS_BASE_URL, then run `scripts/check_ui.py` and `scripts/check_form_layout.py`.

Synthetic write checks: `python scripts/check_hosted_workflows.py https://collegemanagement.onrender.com --exercise-demo`.

Isolated Linux/PostgreSQL container checks: `bash scripts/check_container.sh`.

Temporary ownership status: `python scripts/neon_claimable.py status`. Run its `claim` action only when ready to accept and rewire the rotated credentials.

The absent attendance/notification workflows remain explicitly deferred. This verification does not assert recovery of records from the old missing database, permanent ownership of the temporary project, or execution against a live MySQL database.
