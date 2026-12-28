"""Compatibility entry point; prefer setup-demo.ps1 or setup-demo.sh on a fresh clone."""
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'student_management_system.settings_local')
import django
django.setup()
from django.core.management import call_command
call_command('migrate', interactive=False)
call_command('seed_demo')
