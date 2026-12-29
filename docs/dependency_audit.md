# Dependency and deployment audit

Date: 29 December 2026.

This report records the audited state at `cdc9573` before the subsequent hosting repair. The original findings are preserved below; see the repair status at the end for what has since been corrected.

Comparison: `6bfac8d` (14 June 2023, the last requirements change before 2026) against `cdc9573` (current code, including the Gunicorn repair). This audit examines the original requirements, actual original imports/calls, settings and URL configuration, current replacements, package dependency metadata, and an isolated Linux startup. It does not restore historical package versions or change deployment settings.

## Findings that require correction

The refactor preserved local application workflows but did not preserve the hosted deployment contract. Removing packages by checking current view imports was insufficient: server processes, environment-based database selection, database drivers, runtime selection, and static serving also have consumers.

| Area | Historical evidence | Current behavior | Required action |
| --- | --- | --- | --- |
| Web server | `gunicorn==20.1.0`; Render's configured start command runs Gunicorn | Removed in `c3b3780`; subsequently restored as `27.0.1` for Unix in `cdc9573` | Keep Gunicorn. Use `config.wsgi:application`; verify actual Linux startup, not only development-server checks. |
| Database URL | `student_management_system/settings.py:102–103` selected `dj_database_url.parse(os.environ.get('DATABASE_URL'))` | `config/settings.py` does not read `DATABASE_URL`; it selects local SQLite | Restore environment-based database selection, while keeping an explicit local SQLite fallback for local use. Installing the parser alone does not restore this behavior. |
| Database drivers | Requirements included both `psycopg2` and `PyMySQL`; `student_management_system/__init__.py:3` called `pymysql.install_as_MySQLdb()` | Neither server database backend is declared/configured in the current requirements/settings | Confirm the existing deployment's database URL scheme and retain its driver. PostgreSQL requires the original psycopg2-compatible backend; MySQL requires the MySQL driver/adapter. Do not migrate production to an empty SQLite file or invent a new database. |
| Static assets | Old URLs explicitly called `static(...)` and `staticfiles_urlpatterns()` at lines 159/161, with `DEBUG=True`. WhiteNoise was listed but not wired into middleware/WSGI. | Development-server checks serve assets, but Gunicorn returns 404 for the current CSS | Restore actual hosted static serving. WhiteNoise plus middleware and build-time `collectstatic` is a reasonable Render solution. Its historical listing alone was not evidence that it previously served files. |
| Runtime selection | `runtime.txt` declared `Python-3.11.1` | Local setup selects Python 3.11; the repository has no current Render-supported Python selection file | Set and verify the hosted Python version independently of local setup, using `.python-version` or Render's `PYTHON_VERSION`. A local uv command does not pin Render's build interpreter. Do not blindly restore an old patch version/file format. |
| Allowed hosts | Original `ALLOWED_HOSTS=['*']` | Current list permits only localhost/testserver; a hosted-style host returns 400 | Configure the actual deployed host, preferably from explicit environment settings/Render's external hostname. Do not restore unrestricted `*` just to make the error disappear. |

Gunicorn was a definite incorrect removal. The database URL integration was another definite lost capability. Driver removal was not justified without checking the deployed database. Static serving was also lost, even though the old WhiteNoise package itself was inactive. Removing the runtime declaration without checking Render was not justified either.

## Every original dependency

There were 23 entries in the 2023 requirements. "Not directly listed" is different from "missing": packages such as asgiref and sqlparse are installed through Django.

| Package | 2023 version | Evidence and current evaluation | Decision |
| --- | --- | --- | --- |
| Django | 4.1.5 | Framework used throughout; current pin is unchanged. | Required; retained. Framework upgrades need their own compatibility/security work. |
| gunicorn | 20.1.0 | Invoked by Render, not imported by views. Current Unix pin is 27.0.1. | Required for this deployment; incorrect removal, now restored. |
| dj-database-url | 2.0.0 | Original settings actively parsed `DATABASE_URL`. That code was replaced by SQLite-only settings. | Restore this capability and its dependency. Not an unused package simply because the replacement settings stopped importing it. |
| psycopg2 | 2.9.6 | PostgreSQL driver declared in original deployment requirements. Required when the existing database URL selects PostgreSQL. | Retain/restore if PostgreSQL is the deployed backend; confirm the backend before choosing/pinning a supported driver build. |
| PyMySQL | 1.0.2 | Original project package actively installed its MySQLdb compatibility adapter. | Retain/restore the adapter and package if MySQL remains supported/deployed. The deployment audit had not established that it was safe to drop. |
| whitenoise | 6.4.0 | No original middleware, WSGI wrapper or other activation found. Old debug URL handlers provided static serving instead. | Not proven historically active; add/configure it if selected to replace the lost hosted static-serving behavior. Package installation alone is insufficient. |
| django-heroku | 0.3.1 | No import or `django_heroku.settings(...)` call in the original project. Render is the target. | No demonstrated need to restore. Configure the needed database/static behavior explicitly. |
| django-crispy-forms | 1.14.0 | Not in original `INSTALLED_APPS`; no crispy usage found in original app templates/project. Current forms use Django rendering. | Removal supported by evidence; no restoration needed. |
| djangorestframework | 3.14.0 | Original admin handlers used `api_view`, `Response`, CreateAPIView and serializers. Current form/JSON workflows use Django forms and JsonResponse. | An intentional replacement, not a missing dependency. Preserve response/access contracts when verifying retained endpoints; reinstalling DRF is unnecessary for the current implementation. |
| pandas | 2.0.2 | Original admin imports called `pd.read_excel`; its models import was unused. Current workbook operations are implemented with openpyxl, with real-workbook and rollback tests. | An intentional replacement. No reason to restore pandas for the retained XLSX workflows. |
| requests | 2.28.2 | Imported in original view modules, but no active requests calls were found there. No current application requests consumer. | No demonstrated reason to restore. |
| asgiref | 3.6.0 | Required by Django (`>=3.5.2,<4` in the installed Django metadata). Still installed through Django. | Do not restore merely as a historical top-level pin. It remains necessary transitively. |
| sqlparse | 0.4.3 | Required by Django; still installed through Django. | Same: required transitively, not missing. |
| tzdata | 2022.7 | Required through Django on Windows; also used by the former pandas dependency. Current local environment includes it. | Keep platform requirements handled by package metadata. Linux timezone availability must be verified for its runtime; do not assume removal of the old direct pin means timezone support is absent. |
| typing_extensions | 4.6.2 | A dependency of original dj-database-url, not imported by application code. | Let the selected database URL package declare it; not a separate feature restoration. |
| pytz | 2022.7.1 | Former pandas dependency. No direct app use or `USE_DEPRECATED_PYTZ` configuration found; current Django uses zoneinfo. | No demonstrated direct need after pandas replacement. Re-evaluate if a retained dependency requires it. |
| cryptography | 40.0.2 | No direct application use. PyMySQL's optional `rsa` extra requires it for supported SHA-2/RSA authentication paths. | Conditional: do not call it universally unused without checking the deployed MySQL authentication mode. Prefer expressing the required PyMySQL extra if that path is needed. |
| cffi | 1.15.1 | Support dependency associated with cryptography, not a direct application consumer. | Let the selected crypto/auth dependency declare it when needed; no unconditional restoration. |
| pycparser | 2.21 | Support dependency associated with cffi. | Same: transitive/conditional, not a direct application feature. |
| certifi | 2022.12.7 | Declared by requests; no independent app consumer identified. | No separate restoration if requests is genuinely unnecessary; retain if a selected dependency requires it. |
| charset-normalizer | 3.1.0 | Declared by requests; no independent app consumer identified. | Same. |
| idna | 3.4 | Declared by requests; no independent app consumer identified. | Same. |
| urllib3 | 1.26.15 | Declared by requests; no independent app consumer identified. The standard-library `urllib` is a different module. | Same; do not confuse it with the standard-library HTTP helpers used by verification scripts. |

## New dependencies and platform constraints

- `openpyxl`: required by the current spreadsheet reader, writer, seed samples and tests. It replaces the actual pandas XLSX consumer; its `et-xmlfile` dependency is installed automatically.
- `playwright`: used by the committed browser verification scripts. It is included in the unified file at the user's request; it is not required to handle web requests. Browser installation/Chrome availability is separate from installing the Python package.
- `ruff`: used for lint/format verification and also included in the unified file by request. It is not an application runtime requirement.
- Gunicorn is intentionally skipped on Windows and installed on Unix. Consequently, successful Windows setup never demonstrated that Render could start the server. The audit now includes an actual Linux startup.

The 2023 list mixes application, deployment and transitive dependencies. Restoring all old pins would not reconstruct the deleted settings/URL behavior and would not, by itself, be a deployment repair.

## Isolated Linux verification performed

Environment: Ubuntu 24.04 under WSL, a disposable uv-created Python 3.11.17 environment, the current unified requirements, Gunicorn 27.0.1, and a temporary SQLite path. No local demo database or hosted database was used. The Gunicorn process was stopped and the temporary environment removed after the checks.

| Check | Observed result | Meaning |
| --- | --- | --- |
| Fresh Linux dependency install | Succeeded | The current requirements resolve/install for this Linux/Python combination. |
| Actual `gunicorn config.wsgi:application` startup | Succeeded | The immediate missing-command problem is repaired. |
| Login GET with localhost host | HTTP 200 | The WSGI application boots. This is not a full database/workflow test. |
| Dummy PostgreSQL `DATABASE_URL` set during settings inspection | Selected engine remained `django.db.backends.sqlite3` | Hosted database selection is currently ignored; no attempt to connect to the dummy PostgreSQL endpoint was made. |
| `/static/portal/css/portal.css` through Gunicorn | HTTP 404 | Development-server asset checks hid the missing deployed static-serving behavior. |
| Request with a hosted-style `audit-service.onrender.com` Host header | HTTP 400 | Current allowed-host configuration rejects a hosted hostname. This was a local simulation, not a request to the live Render service. |

These results explain why the earlier Windows/Django-client checks were not enough. The earlier data/migration preservation checks concern the local baseline and do not prove continued access to a hosted database.

## Repair order supported by this audit

1. Keep the Gunicorn fix and corrected project entry point.
2. Confirm the existing Render database backend (only the URL scheme is needed, not credentials); restore `DATABASE_URL` handling and that backend's driver. Keep original app labels/migrations and never seed or reset an existing hosted database by default.
3. Configure expected hostnames, environment-provided secrets and appropriate debug/demo behavior. Some unsafe defaults existed before the refactor too; copying old settings wholesale is not an acceptable fix.
4. Configure production static serving and a build-time collection step, then test real CSS/font/image HTTP requests through Gunicorn.
5. Declare a Render-supported Python 3.11 selection and check whether a dashboard `PYTHON_VERSION` override takes precedence.
6. Run a Linux release smoke test and verify the actual hosted deploy/database before calling deployment complete. Existing local regression tests remain necessary, but are not sufficient for that claim.

This audit changes only this report. Requirements, runtime configuration, database selection and the deployment service have not been modified as part of the evaluation.

## Evidence and references

- Git baseline: `git show 6bfac8d:requirements.txt`, original project settings/init/URLs, original application handlers/serializers/templates, and original `runtime.txt`.
- Removal checkpoint: `c3b3780` replaced the historical dependency list with the local minimal list and removed `runtime.txt`. Package/settings extraction in `ff369c1` replaced the original `DATABASE_URL` configuration; JSON/import replacements were traced through their feature commits.
- Current checkpoint: `cdc9573` restores Unix Gunicorn; the other hosted configuration gaps remain observable above.
- Installed package metadata was checked to distinguish direct and transitive requirements; original PyMySQL adapter use was confirmed from source.
- [Render Django deployment guide](https://render.com/docs/deploy-django): database URL/driver integration and WhiteNoise/static configuration.
- [Render Python version selection](https://render.com/docs/python-version): `.python-version`, `PYTHON_VERSION`, and override precedence.
- [PyMySQL installation/authentication extras](https://pymysql.readthedocs.io/en/latest/user/installation.html): conditional RSA/SHA-2 authentication dependency.
- [Django 4.1 database backend requirements](https://docs.djangoproject.com/en/4.1/ref/databases/): backend/driver responsibilities.


## Subsequent repair status

The app now restores dj-database-url 2.0.0, a psycopg2-compatible binary driver (2.9.11) to avoid a local C/libpq toolchain requirement, PyMySQL 1.1.2 with its optional RSA authentication dependencies, and WhiteNoise 6.4.0. The binary PostgreSQL distribution retains the psycopg2 API used by Django 4.1. The original 2023 package list was not blindly reinstalled. Gunicorn remains installed for Unix.

Settings honor the existing database URL, add Render's supplied external hostname, configure WhiteNoise source-file serving, and require a private secret for hosting. Local SQLite behavior and all numbered migrations remain preserved. No live database migration or seed was run during the repair. A `.python-version` file declares the 3.11 series; the supplied Render logs confirm that `PYTHON_VERSION` was already set to 3.11.1, so deleting the old runtime declaration did not change the interpreter in this particular failed deploy.

The actual Docker/Gunicorn image passed all 40 tests against disposable PostgreSQL, all migration steps, all three secure/CSRF login flows, and HTTP 200 checks for 26 real assets. Unknown hostnames were rejected without a debug traceback. The image is non-root and excludes local secrets/data. These checks are reproducible with `bash scripts/check_container.sh`. MySQL backend loading was verified; a live MySQL server was not exercised. These results do not by themselves certify the existing remote database or hosted service.
