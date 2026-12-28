"""Check the Windows bootstrap from a disposable source-only directory."""
from pathlib import Path
import os
import shutil
import subprocess
import tempfile

SOURCE = Path(__file__).resolve().parent.parent
if os.name != 'nt':
    raise SystemExit('This verifier runs the Windows bootstrap; use setup-demo.sh on macOS/Linux.')
temporary = Path(tempfile.mkdtemp(prefix='rns-setup-smoke-')).resolve()
temp_parent = Path(tempfile.gettempdir()).resolve()
assert temporary.parent == temp_parent and temporary.name.startswith('rns-setup-smoke-')
try:
    for name in ('manage.py', 'requirements-demo.txt', 'setup-demo.ps1'):
        shutil.copy2(SOURCE / name, temporary / name)
    for name in ('student_management_app', 'student_management_system'):
        shutil.copytree(SOURCE / name, temporary / name,
                        ignore=shutil.ignore_patterns('__pycache__', 'static'))
    environment = os.environ.copy()
    environment.pop('RNS_DEMO_DATABASE', None)
    result = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass',
                             '-File', str(temporary / 'setup-demo.ps1'), '-NoStart'],
                            cwd=temporary, env=environment, text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    print(result.stdout[-5000:], flush=True)
    assert result.returncode == 0, result.returncode
    code = '\n'.join([
        'import os',
        "os.environ['DJANGO_SETTINGS_MODULE']='student_management_system.settings_local'",
        'import django',
        'django.setup()',
        'from django.test import Client',
        'from student_management_app.models import Students, Staff, Subjects, TestScores',
        'assert (Students.objects.count(),Staff.objects.count(),Subjects.objects.count(),TestScores.objects.count())==(18,6,9,51)',
        "for role in ['admin','staff','student']:",
        '    client=Client()',
        "    response=client.post('/doLogin',{'email':role+'@rns.local','password':'RnsDemo123!'},follow=True)",
        "    assert response.status_code==200 and '_auth_user_id' in client.session",
        "print('Fresh environment: migrations, demo relationships and all three logins passed.')",
    ])
    verification = subprocess.run([str(temporary / '.venv/Scripts/python.exe'), '-c', code],
                                  cwd=temporary, env=environment, text=True,
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    print(verification.stdout, flush=True)
    assert verification.returncode == 0
finally:
    # Delete only the exact disposable directory created above, under the OS temp root.
    assert temporary.resolve().parent == temp_parent
    assert temporary.name.startswith('rns-setup-smoke-')
    shutil.rmtree(temporary)
