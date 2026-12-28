"""Isolated SQLite settings for the local portfolio demo."""
import os
os.environ.setdefault('DATABASE_URL', 'sqlite:///db.local.sqlite3')
from .settings import *

DEMO_MODE = True
DATABASES = {'default': {
    'ENGINE': 'django.db.backends.sqlite3',
    'NAME': Path(os.environ.get('RNS_DEMO_DATABASE', str(BASE_DIR / 'db.local.sqlite3'))),
}}
ALLOWED_HOSTS = ['localhost', '127.0.0.1', 'testserver']
