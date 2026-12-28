Set-Location $PSScriptRoot
& .\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000 --noreload --settings=student_management_system.settings_local
