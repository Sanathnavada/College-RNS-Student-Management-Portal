"""Capture/verify schema, application data and original migration history locally."""

import argparse
import hashlib
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
parser = argparse.ArgumentParser()
parser.add_argument("--capture", action="store_true")
parser.add_argument("--database", type=Path)
args = parser.parse_args()
state = ROOT / "var" / "refactor_baseline"
manifest = ROOT / "docs" / "migration_manifest.json"
migrations = ROOT / "portal" / "migrations"
hashes = {
    p.name: hashlib.sha256(
        p.read_text(encoding="utf-8").replace("\r\n", "\n").encode()
    ).hexdigest()
    for p in sorted(migrations.glob("*.py"))
    if p.name != "__init__.py"
}
database = args.database or (
    ROOT / "var/db.local.sqlite3"
    if (ROOT / "var/db.local.sqlite3").exists()
    else ROOT / "db.local.sqlite3"
)
assert database.is_file(), f"Database not found: {database}"


def fingerprint(connection):
    schema = connection.execute(
        "SELECT name, sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
    ).fetchall()
    records = {}
    for name, _ in schema:
        if not name.startswith("student_management_app_"):
            continue
        columns = [
            row[1]
            for row in connection.execute(f'PRAGMA table_info("{name}")')
            if row[1] != "last_login"
        ]
        quoted = ",".join('"' + value + '"' for value in columns)
        rows = connection.execute(
            f'SELECT {quoted} FROM "{name}" ORDER BY id'
        ).fetchall()
        records[name] = {
            "count": len(rows),
            "digest": hashlib.sha256(
                json.dumps(rows, default=str).encode()
            ).hexdigest(),
        }
    applied = connection.execute(
        "SELECT app,name FROM django_migrations ORDER BY app,name"
    ).fetchall()
    identities = connection.execute(
        "SELECT id,app_label,model FROM django_content_type ORDER BY id"
    ).fetchall()
    permissions = connection.execute(
        "SELECT id,content_type_id,codename FROM auth_permission ORDER BY id"
    ).fetchall()
    return {
        "schema": schema,
        "records": records,
        "applied": applied,
        "content_types": identities,
        "permissions": permissions,
    }


with sqlite3.connect(database) as connection:
    current = json.loads(json.dumps(fingerprint(connection)))
    if args.capture:
        state.mkdir(parents=True, exist_ok=True)
        backup = state / "before.sqlite3"
        assert not backup.exists(), (
            "Baseline backup already exists; capture will not overwrite it."
        )
        with sqlite3.connect(backup) as destination:
            connection.backup(destination)
        (state / "database.json").write_text(
            json.dumps(current, indent=2), encoding="utf-8"
        )
        manifest.parent.mkdir(parents=True, exist_ok=True)
        manifest.write_text(json.dumps(hashes, indent=2) + "\n", encoding="utf-8")
        print(f"Consistent backup and baseline captured in {state}")
    else:
        assert hashes == json.loads(manifest.read_text()), (
            "Original migrations changed."
        )
        assert current == json.loads((state / "database.json").read_text()), (
            "Existing schema, records or identities changed."
        )
        print(
            "Preserved: original migrations, schema, application records, content types and permissions."
        )
