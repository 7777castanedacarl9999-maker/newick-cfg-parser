"""Run the catalogued test set and report actual against expected.

The expected results live in data/manifest.csv, not in this file. That is
deliberate: the manifest is written from the specification before the program
runs, so a disagreement here means the program and the specification differ,
not that a test needs updating. Never edit the manifest to make a test pass.

    python -m tests.run_tests                 # everything that can run yet
    python -m tests.run_tests --category Invalid
    python -m tests.run_tests --id TREE-V01
    python -m tests.run_tests --record tests/test-record.csv

Modules that do not exist yet are reported as SKIP, not as failures, so this
runner is useful from the first module onward.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import importlib
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
MANIFEST = REPO_ROOT / "data" / "manifest.csv"

# Categories whose files are Newick strings fed to the parser.
TREE_CATEGORIES = {
    "Valid, normal", "Valid, boundary", "Invalid", "Performance", "Comparison",
}


def load_parser():
    """Return a callable(text) -> bool, or None if the parser is not built yet.

    The parser module is expected to expose one of these, in order of
    preference:

        parse(text)      raises on invalid input, returns a parse tree
        is_valid(text)   returns True or False

    Adjust the names here if the group settles on different ones.
    """
    sys.path.insert(0, str(REPO_ROOT))
    try:
        mod = importlib.import_module("src.parser")
    except Exception:
        return None

    if hasattr(mod, "is_valid"):
        return lambda text: bool(mod.is_valid(text))

    if hasattr(mod, "parse"):
        def run(text: str) -> bool:
            try:
                mod.parse(text)
                return True
            except Exception:
                return False
        return run

    return None


def load_grammar_loader():
    """Return a callable(path) -> bool, or None if grammar.py is not built yet."""
    sys.path.insert(0, str(REPO_ROOT))
    try:
        mod = importlib.import_module("src.grammar")
    except Exception:
        return None

    for name in ("load_grammar", "load", "Grammar"):
        fn = getattr(mod, name, None)
        if fn is None:
            continue

        def run(path: str, _fn=fn) -> bool:
            try:
                _fn(path)
                return True
            except Exception:
                return False
        return run

    return None


def read_manifest() -> list[dict[str, str]]:
    with MANIFEST.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--category", help="Only rows in this manifest category")
    ap.add_argument("--id", dest="test_id", help="Only this test ID")
    ap.add_argument("--record", type=Path, help="Append results to this CSV")
    ap.add_argument("--tester", default="", help="Name recorded with the results")
    ap.add_argument("--verbose", action="store_true", help="Show every row")
    args = ap.parse_args()

    rows = read_manifest()
    if args.category:
        rows = [r for r in rows if r["Category"] == args.category]
    if args.test_id:
        rows = [r for r in rows if r["ID"] == args.test_id]

    if not rows:
        print("No manifest rows matched.")
        return 1

    parse = load_parser()
    load_grammar = load_grammar_loader()

    if parse is None:
        print("note: src/parser.py not found — tree cases will be skipped")
    if load_grammar is None:
        print("note: src/grammar.py not found — grammar cases will be skipped")
    print()

    passed = failed = skipped = 0
    failures: list[tuple[str, str, str, str]] = []
    records: list[dict[str, str]] = []
    today = dt.date.today().isoformat()

    for row in rows:
        test_id = row["ID"]
        path = REPO_ROOT / row["File"]
        expected = row["Expected Result"].strip().lower()

        if not path.exists():
            print(f"MISSING  {test_id:<18} {row['File']}")
            failed += 1
            continue

        is_tree = row["Category"] in TREE_CATEGORIES
        runner = parse if is_tree else load_grammar

        if runner is None:
            skipped += 1
            if args.verbose:
                print(f"SKIP     {test_id:<18} {row['What it tests']}")
            continue

        try:
            if is_tree:
                actual_accept = runner(path.read_text(encoding="utf-8"))
            else:
                actual_accept = runner(str(path))
            actual = "accept" if actual_accept else "reject"
            error = ""
        except Exception as exc:  # a crash is a failure, not a rejection
            actual = f"ERROR: {type(exc).__name__}"
            error = str(exc)[:200]

        ok = actual == expected
        if ok:
            passed += 1
            if args.verbose:
                print(f"PASS     {test_id:<18} {row['What it tests']}")
        else:
            failed += 1
            print(f"FAIL     {test_id:<18} expected {expected}, got {actual}")
            if error:
                print(f"         {error}")
            failures.append((test_id, row["What it tests"], expected, actual))

        records.append({
            "Test ID": test_id,
            "Requirement or objective": row["What it tests"],
            "Module tested": "parser.py" if is_tree else "grammar.py",
            "Formal model": "CFG",
            "Input grammar or machine": "newick.txt" if is_tree else path.name,
            "Input string or token stream": row["File"],
            "Expected output": row["Expected Result"],
            "Actual output": actual,
            "Pass or fail": "Pass" if ok else "Fail",
            "Tester": args.tester,
            "Date": today,
            "Defect found": "" if ok else f"expected {expected}, got {actual}",
            "Corrective action": "",
            "Retest result": "",
        })

    print()
    print(f"passed {passed}    failed {failed}    skipped {skipped}")

    if failures:
        print("\nFailures:")
        for test_id, what, expected, actual in failures:
            print(f"  {test_id:<18} {what:<34} expected {expected}, got {actual}")
        print("\nFix the program or log why the specification was wrong.")
        print("Do not edit the manifest to make these pass.")

    if args.record and records:
        new = not args.record.exists()
        with args.record.open("a", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(records[0].keys()))
            if new:
                w.writeheader()
            w.writerows(records)
        print(f"\n{len(records)} rows appended to {args.record}")

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
