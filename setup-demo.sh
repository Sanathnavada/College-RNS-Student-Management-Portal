#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
no_start=false
port=8000
while [ "$#" -gt 0 ]; do
  case "$1" in
    --no-start) no_start=true; shift ;;
    --port) port="${2:?Specify a port}"; shift 2 ;;
    *) echo "Usage: bash setup-demo.sh [--no-start] [--port 8000]" >&2; exit 1 ;;
  esac
done
if [[ ! "$port" =~ ^[0-9]+$ ]] || ((port < 1 || port > 65535)); then echo 'Invalid port' >&2; exit 1; fi
if command -v uv >/dev/null 2>&1; then uv_tool="$(command -v uv)";
else
  uv_tool="$PWD/.bootstrap/bin/uv"
  if [ ! -x "$uv_tool" ]; then
    command -v python3 >/dev/null 2>&1 || { echo 'Install Python 3.9+ and re-run this script.' >&2; exit 1; }
    python3 -m venv .bootstrap
    .bootstrap/bin/python -m pip install uv==0.14.0
  fi
fi
export UV_PYTHON_INSTALL_DIR="$PWD/.python"
if [ ! -x .venv/bin/python ]; then "$uv_tool" venv --python 3.11 .venv; fi
.venv/bin/python -c 'import sys; assert sys.version_info[:2] == (3, 11), "Use a Python 3.11 .venv for this legacy app"'
"$uv_tool" pip install --python .venv/bin/python -r requirements-demo.txt
.venv/bin/python manage.py migrate --noinput --settings=student_management_system.settings_local
.venv/bin/python manage.py seed_demo --settings=student_management_system.settings_local
.venv/bin/python manage.py check --settings=student_management_system.settings_local
echo "Ready: http://127.0.0.1:$port/"
if [ "$no_start" = false ]; then
  exec .venv/bin/python manage.py runserver "127.0.0.1:$port" --noreload --settings=student_management_system.settings_local
fi
