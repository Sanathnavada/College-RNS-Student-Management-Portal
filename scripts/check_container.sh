#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd)
image="${1:-rns-portal:deployment-check}"
work=$(mktemp -d /tmp/rns-container-check.XXXXXX)
suffix="$$"
network="rns-check-$suffix"
database="rns-db-$suffix"
application="rns-app-$suffix"
network_id=""
database_id=""
application_id=""
cleanup() {
  if [[ -n "$application_id" ]]; then docker rm -f -v "$application_id" >/dev/null 2>&1 || true; fi
  if [[ -n "$database_id" ]]; then docker rm -f -v "$database_id" >/dev/null 2>&1 || true; fi
  if [[ -n "$network_id" ]]; then docker network rm "$network_id" >/dev/null 2>&1 || true; fi
  if [[ "$(realpath -- "$work")" == /tmp/rns-container-check.* ]]; then rm -rf -- "$work"; fi
}
trap cleanup EXIT
chmod 700 "$work"
python3 - "$work/environment" <<'PY'
import os
import secrets
import sys
password=secrets.token_urlsafe(32)
with open(sys.argv[1],'w') as file:
    file.write('POSTGRES_USER=portal\nPOSTGRES_DB=portal\n')
    file.write('POSTGRES_PASSWORD='+password+'\n')
    file.write('DATABASE_URL=postgresql://portal:'+password+'@database:5432/portal\n')
    file.write('SECRET_KEY='+secrets.token_urlsafe(64)+'\n')
    file.write('RENDER=true\nRENDER_EXTERNAL_HOSTNAME=collegemanagement.onrender.com\n')
os.chmod(sys.argv[1],0o600)
PY
docker build --tag "$image" "$root"
network_id=$(docker network create "$network")
database_id=$(docker run --detach --name "$database" --network "$network" --network-alias database \
  --env-file "$work/environment" --tmpfs /var/lib/postgresql/data postgres:15-alpine)
for attempt in {1..60}; do
  if docker exec "$database" pg_isready -U portal -d portal >/dev/null 2>&1; then break; fi
  sleep 0.5
done
docker exec "$database" pg_isready -U portal -d portal
docker run --rm --network "$network" --env-file "$work/environment" "$image" python manage.py migrate --noinput --verbosity 0
docker run --rm --network "$network" --env-file "$work/environment" "$image" python manage.py test portal.tests --noinput
# Seed only this script's isolated database, never a caller's deployment database.
docker run --rm -i --network "$network" --env-file "$work/environment" "$image" python - <<'PY'
import os
from io import StringIO
os.environ['DJANGO_SETTINGS_MODULE']='config.settings'
import django
django.setup()
from django.conf import settings
from django.core.management import call_command
from django.test import override_settings
assert settings.DATABASES['default']['HOST']=='database'
assert settings.DATABASES['default']['NAME']=='portal'
with override_settings(DEMO_MODE=True):
    call_command('seed_demo',stdout=StringIO())
print('Disposable PostgreSQL: full migrations and demo seed passed.')
PY
application_id=$(docker run --detach --name "$application" --network "$network" --env-file "$work/environment" "$image")
docker exec -i "$application" python - <<'PY'
import os
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen
host='collegemanagement.onrender.com'
base='http://127.0.0.1:8000'
headers={'Host':host,'X-Forwarded-Proto':'https'}
for attempt in range(80):
    try:
        with urlopen(Request(base,headers=headers),timeout=2) as response:
            assert response.status==200
        break
    except OSError:
        time.sleep(0.1)
else:
    raise AssertionError('Container did not become ready')
assets=[p.relative_to('/app/portal/static').as_posix() for p in Path('/app/portal/static').rglob('*')
        if p.is_file() and p.suffix.lower() in {'.css','.js','.ttf','.woff','.woff2','.eot','.svg','.webp','.jpeg'}]
for asset in assets:
    with urlopen(Request(base+'/static/'+asset,headers=headers),timeout=5) as response:
        assert response.status==200 and response.read(),asset
try:
    urlopen(Request(base,headers={'Host':'untrusted.example.com'}),timeout=5)
    raise AssertionError('Untrusted host was accepted')
except HTTPError as error:
    assert error.code==400
    assert b'Traceback' not in error.read()
os.environ['DJANGO_SETTINGS_MODULE']='config.settings'
import django
django.setup()
from django.conf import settings
from django.test import Client
assert not settings.DEBUG and not settings.DEMO_MODE
assert settings.DATABASES['default']['ENGINE']=='django.db.backends.postgresql'
assert os.getuid()!=0
for path in ('.env','.git','.venv','.python','db.local.sqlite3','var/refactor_baseline'):
    assert not Path('/app',path).exists(),path
for role in ('admin','staff','student'):
    client=Client(enforce_csrf_checks=True)
    client.get('/accounts/login/',secure=True,HTTP_HOST=host)
    response=client.post('/accounts/login/',{'email':role+'@rns.local','password':'RnsDemo123!',
        'csrfmiddlewaretoken':client.cookies['csrftoken'].value},secure=True,HTTP_HOST=host,HTTP_ORIGIN='https://'+host,follow=True)
    assert response.status_code==200 and '_auth_user_id' in client.session,role
    assert client.cookies['sessionid']['secure']
print(f'Gunicorn container: hosted login 200, {len(assets)} real assets 200, unknown host rejected.')
print('Production-mode PostgreSQL: all three HTTPS/CSRF role logins passed; non-root image excludes local data/secrets.')
PY
printf '%s\n' 'Container deployment check passed; disposable containers, network and data are removed on exit.'
