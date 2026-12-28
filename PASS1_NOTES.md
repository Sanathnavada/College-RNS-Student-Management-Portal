# Pass 1: correctness cleanup

Run locally with `./start-local.ps1` (Python environment and local SQLite settings were prepared in this clone).

Verification:
```
.\.venv\Scripts\python.exe manage.py test student_management_app --settings=student_management_system.settings_local
.\.venv\Scripts\python.exe manage.py check --settings=student_management_system.settings_local
```

Staff can edit and import results only for assigned subjects. Imports additionally require a student in the subject's department and roll back the whole file when a row fails validation. Student profile updates always use the signed-in account. Admin changes, feedback replies, and sign-out use protected requests.

Score limits are configuration, not a universal grading policy: `CIE_SCORE_MAX = 50`, `FINAL_SCORE_MAX = 100`, attendance 0–100%. These apply to the existing raw score fields. This pass does not infer grades, recalculate final scores, change historical marks, or implement a weighted assessment scheme. Settings can be overridden for another institution. Engineering schemes can distinguish raw marks and weighted totals; see https://vtu.ac.in/wp-content/uploads/2023/06/Revised-CIRCULAR-SEE-CIE-2022-scheme-1-1.pdf .

No schema migration or UI redesign is included. The unfinished staff notification menu entry is hidden. Existing environment, database and server files are local setup artifacts.

Verification completed: 23 regression tests pass, including a real XLSX import, role and subject boundaries, CSRF checks, deletion confirmations, profile changes, and populated navigation. Django system checks pass.
