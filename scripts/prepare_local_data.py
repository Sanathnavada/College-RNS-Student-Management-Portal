"""Prepare ignored runtime paths; preserve a legacy SQLite database consistently."""

import hashlib
import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path


def prepare(root):
    if os.environ.get("DATABASE_URL") and not os.environ.get("RNS_DEMO_DATABASE"):
        raise SystemExit(
            "Local demo setup refuses DATABASE_URL. Unset it or explicitly select a local RNS_DEMO_DATABASE."
        )
    root = Path(root).resolve()
    runtime = root / "var"
    runtime.mkdir(exist_ok=True)
    explicit = os.environ.get("RNS_DEMO_DATABASE")
    if explicit:
        database = Path(explicit).expanduser()
        if not database.is_absolute():
            database = root / database
        database.parent.mkdir(parents=True, exist_ok=True)
        print(f"Using explicit database: {database}")
        return database
    source, target = root / "db.local.sqlite3", runtime / "db.local.sqlite3"
    marker = runtime / "legacy_database.json"
    if source.exists():
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        if target.exists():
            if (
                not marker.exists()
                or json.loads(marker.read_text())["source_sha256"] != digest
            ):
                raise SystemExit(
                    "Two database copies need review. Set RNS_DEMO_DATABASE to the intended file; neither copy was overwritten."
                )
        else:
            # Run with the application stopped. SQLite backup also includes committed WAL data.
            with (
                closing(sqlite3.connect(source)) as original,
                closing(sqlite3.connect(target)) as migrated,
            ):
                original.backup(migrated)
                if migrated.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                    raise SystemExit(
                        "Database copy failed its integrity check; the original is retained."
                    )
            marker.write_text(
                json.dumps({"source_sha256": digest, "original": str(source)}, indent=2)
            )
            print(
                "Copied the legacy database into var; the original remains untouched."
            )
    print(f"Using database: {target}")
    return target


if __name__ == "__main__":
    prepare(Path(__file__).resolve().parent.parent)
