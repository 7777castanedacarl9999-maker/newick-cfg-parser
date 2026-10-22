"""Sort loose dataset files into the folder layout named in data/manifest.csv.

The manifest already records the destination path of every test file. This
script reads those paths, finds each file in a source folder, and copies it to
where the manifest says it belongs. It then reports anything missing or extra,
so the dataset and the manifest cannot drift apart unnoticed.

Usage, run from the repository root:

    python tools/organize_dataset.py --source ~/Downloads/newick-files
    python tools/organize_dataset.py --source ~/Downloads/newick-files --move

Nothing is overwritten unless --force is given, and --dry-run shows the plan
without touching the disk.
"""

from __future__ import annotations

import argparse
import csv
import shutil
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
MANIFEST = REPO_ROOT / "data" / "manifest.csv"


def read_manifest(manifest_path: Path) -> list[dict[str, str]]:
    """Return the manifest rows. Fails loudly if a required column is absent."""
    with manifest_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))

    if not rows:
        sys.exit(f"Manifest is empty: {manifest_path}")

    for column in ("ID", "File"):
        if column not in rows[0]:
            sys.exit(f"Manifest has no '{column}' column: {manifest_path}")

    return rows


def index_source(source_dir: Path) -> dict[str, list[Path]]:
    """Map each file name in the source tree to the paths that carry it."""
    found: dict[str, list[Path]] = {}
    for path in source_dir.rglob("*"):
        if path.is_file():
            found.setdefault(path.name, []).append(path)
    return found


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        required=True,
        type=Path,
        help="Folder holding the loose .nwk and .txt files",
    )
    parser.add_argument(
        "--manifest", type=Path, default=MANIFEST, help="Manifest CSV to follow"
    )
    parser.add_argument(
        "--move", action="store_true", help="Move instead of copying"
    )
    parser.add_argument(
        "--force", action="store_true", help="Overwrite a file already in place"
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="Report the plan, change nothing"
    )
    args = parser.parse_args()

    source_dir = args.source.expanduser().resolve()
    if not source_dir.is_dir():
        sys.exit(f"Source folder not found: {source_dir}")

    rows = read_manifest(args.manifest)
    available = index_source(source_dir)

    placed: list[str] = []
    skipped: list[str] = []
    missing: list[str] = []
    ambiguous: list[str] = []

    for row in rows:
        destination = REPO_ROOT / row["File"]
        name = destination.name
        candidates = available.get(name, [])

        if not candidates:
            missing.append(f"{row['ID']}  ({row['File']})")
            continue

        if len(candidates) > 1:
            locations = ", ".join(str(p) for p in candidates)
            ambiguous.append(f"{name}: {locations}")
            continue

        if destination.exists() and not args.force:
            skipped.append(f"{name} (already in place)")
            continue

        if args.dry_run:
            placed.append(f"{candidates[0]} -> {row['File']}")
            continue

        destination.parent.mkdir(parents=True, exist_ok=True)
        if args.move:
            shutil.move(str(candidates[0]), destination)
        else:
            shutil.copy2(candidates[0], destination)
        placed.append(f"{name} -> {row['File']}")

    expected_names = {Path(row["File"]).name for row in rows}
    extra = sorted(set(available) - expected_names)

    verb = "Would place" if args.dry_run else "Placed"
    print(f"{verb}: {len(placed)}")
    for line in placed:
        print(f"  {line}")

    for label, entries in (
        ("Already in place", skipped),
        ("MISSING from the source folder", missing),
        ("AMBIGUOUS — same name in several places", ambiguous),
        ("In the source folder but not in the manifest", extra),
    ):
        if entries:
            print(f"\n{label}: {len(entries)}")
            for line in entries:
                print(f"  {line}")

    if missing or ambiguous:
        print("\nResolve the entries above before committing the dataset.")
        return 1

    print("\nEvery manifest row has its file.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
