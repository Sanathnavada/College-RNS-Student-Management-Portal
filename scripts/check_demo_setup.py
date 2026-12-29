"""Verify a disposable source-only Windows checkout, including HTTP static assets."""

import os
import shutil
import socket
import stat
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.request import urlopen

SOURCE = Path(__file__).resolve().parent.parent
if os.name != "nt":
    raise SystemExit(
        "This verifier checks Windows; setup_demo.sh also has a syntax check."
    )

temporary = Path(tempfile.mkdtemp(prefix="rns-setup-smoke-")).resolve()
temp_parent = Path(tempfile.gettempdir()).resolve()
server = None
log = None
try:
    for name in ("manage.py", "requirements.txt", "setup_demo.ps1"):
        shutil.copy2(SOURCE / name, temporary / name)
    for name in ("portal", "config", "scripts"):
        shutil.copytree(
            SOURCE / name,
            temporary / name,
            ignore=shutil.ignore_patterns("__pycache__"),
        )
    environment = os.environ.copy()
    for key in (
        "RNS_ENV",
        "RNS_DEMO_DATABASE",
        "DATABASE_URL",
        "RENDER",
        "RENDER_EXTERNAL_HOSTNAME",
    ):
        environment.pop(key, None)
    environment["PATH"] = (
        str(Path(sys._base_executable).parent) + os.pathsep + environment["PATH"]
    )
    for run in range(2):
        result = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(temporary / "setup_demo.ps1"),
                "-NoStart",
            ],
            cwd=temporary,
            env=environment,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        print(result.stdout[-3500:], flush=True)
        assert result.returncode == 0, result.returncode
    python = temporary / ".venv/Scripts/python.exe"
    code = """
import os
os.environ['DJANGO_SETTINGS_MODULE']='config.settings'
import django
django.setup()
from django.test import Client
from portal.models import Students, Staff, Subjects, TestScores
assert (Students.objects.count(),Staff.objects.count(),Subjects.objects.count(),TestScores.objects.count())==(18,6,9,51)
for role in ['admin','staff','student']:
    client=Client()
    response=client.post('/accounts/login/', {'email':role+'@rns.local','password':'RnsDemo123!'},follow=True)
    assert response.status_code==200 and '_auth_user_id' in client.session
print('Fresh environment: full migrations, repeated setup, demo relationships and all three logins passed.')
"""
    subprocess.run(
        [str(python), "-c", code], cwd=temporary, env=environment, check=True
    )
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    log = (temporary / "var/smoke_server.log").open("w")
    server = subprocess.Popen(
        [str(python), "manage.py", "runserver", f"127.0.0.1:{port}", "--noreload"],
        cwd=temporary,
        env=environment,
        stdout=log,
        stderr=log,
    )
    base = f"http://127.0.0.1:{port}"
    for attempt in range(60):
        try:
            with urlopen(base, timeout=2) as response:
                assert response.status == 200
            break
        except OSError:
            if server.poll() is not None:
                raise AssertionError("Fresh server exited")
            time.sleep(0.25)
    else:
        raise AssertionError("Fresh server did not start")
    assets = [
        p.relative_to(temporary / "portal/static").as_posix()
        for p in (temporary / "portal/static").rglob("*")
        if p.is_file()
        and p.suffix.lower()
        in {".css", ".js", ".ttf", ".woff", ".woff2", ".eot", ".svg", ".webp", ".jpeg"}
    ]
    for asset in assets:
        with urlopen(base + "/static/" + asset, timeout=5) as response:
            assert response.status == 200 and response.read(), asset
    print(
        f"Fresh source-only server: {len(assets)} real assets returned HTTP 200.",
        flush=True,
    )
finally:
    if server:
        subprocess.run(
            ["taskkill", "/PID", str(server.pid), "/T", "/F"], capture_output=True
        )
        server.wait(timeout=15)
    if log:
        log.close()
    assert temporary.resolve().parent == temp_parent and temporary.name.startswith(
        "rns-setup-smoke-"
    )

    def remove_readonly(function, path, error):
        os.chmod(path, stat.S_IWRITE)
        function(path)

    for cleanup_attempt in range(10):
        try:
            shutil.rmtree(temporary, onerror=remove_readonly)
            break
        except PermissionError:
            if cleanup_attempt == 9:
                raise
            time.sleep(0.5)
