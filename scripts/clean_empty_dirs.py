"""Remove empty project directories without entering environments or runtime data."""

import argparse
import stat
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROTECTED = {
    ".git",
    ".venv",
    ".python",
    "var",
    ".idea",
    ".bootstrap",
    "env",
    "venv",
    "node_modules",
}


def remove_empty_dirs(root, *, dry_run=False):
    root = Path(root).resolve()
    removed = []

    def visit(directory):
        empty = True
        for entry in directory.iterdir():
            attributes = entry.lstat()
            # Never follow symlinks, Windows junctions, or other reparse points.
            linked = entry.is_symlink() or bool(
                getattr(attributes, "st_file_attributes", 0)
                & stat.FILE_ATTRIBUTE_REPARSE_POINT
            )
            if linked or not entry.is_dir() or entry.name in PROTECTED:
                empty = False
            elif not visit(entry):
                empty = False
        if empty and directory != root:
            if not dry_run:
                directory.rmdir()
            removed.append(directory.relative_to(root))
            return True
        return False

    visit(root)
    return removed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dry-run", action="store_true", help="List directories without deleting them"
    )
    args = parser.parse_args()
    if not (ROOT / "manage.py").is_file() or not (ROOT / "portal").is_dir():
        parser.error("Run this script from its portal repository location.")
    removed = remove_empty_dirs(ROOT, dry_run=args.dry_run)
    for path in removed:
        print(f"{'Would remove' if args.dry_run else 'Removed'}: {path}")
    print(f"{len(removed)} empty directories {'found' if args.dry_run else 'removed'}.")
