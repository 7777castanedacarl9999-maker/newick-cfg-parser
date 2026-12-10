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

# Categories whose expected result is NOT "does this file load as a grammar".
# A CNF Check case marked Reject is a perfectly well-formed grammar that is
# not in Chomsky Normal Form; the question is put to the form verifier, not
# to the loader. Routing these to load_grammar would mark GRAM-F02 and
# GRAM-F04 as failures when the loader is behaving correctly.
FORM_CATEGORIES = {
    "CNF Check": ("src.cnf", "is_chomsky_normal_form"),
    "GNF Check": ("src.gnf", "is_greibach_normal_form"),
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


def load_form_checker(category: str):
    """Return a callable(path) -> bool for a normal-form category, or None.

    The checker loads the grammar and asks whether it satisfies the form.
    A file that is not a valid grammar at all is a failure of the test, not
    a negative answer, so the exception is allowed to propagate.
    """
    module_name, function_name = FORM_CATEGORIES[category]
    sys.path.insert(0, str(REPO_ROOT))
    try:
        mod = importlib.import_module(module_name)
        check = getattr(mod, function_name)
        grammar_mod = importlib.import_module("src.grammar")
        loader = getattr(grammar_mod, "load_grammar")
    except Exception:
        return None

    return lambda path: bool(check(loader(path)))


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
        if is_tree:
            runner = parse
        elif row["Category"] in FORM_CATEGORIES:
            runner = load_form_checker(row["Category"])
        else:
            runner = load_grammar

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
            "Module tested": "parser.py" if is_tree else FORM_CATEGORIES.get(row["Category"], ("grammar.py",))[0],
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

    if not args.category and not args.test_id:
        final_passed, final_failed = run_final_checks(args.verbose)
        passed += final_passed
        failed += final_failed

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


COMPARISON_EXPECTED = REPO_ROOT / "data" / "comparison-expected.csv"


def run_final_checks(verbose: bool = False) -> tuple[int, int]:
    """Final-term checks: comparison engine, Turing machine, automaton lexer.

    Expected values come from data/comparison-expected.csv (derived by hand
    before the engine existed) or from an independent oracle: the brute-force
    agreement search, the bracket counter, and the hand-written lexer.
    """
    sys.path.insert(0, str(REPO_ROOT))
    from src.lexer import LexicalError, tokenize
    from src.mast import compare_text, mast_bruteforce
    from src.parser import is_valid, parse
    from src.subset import AutomatonLexer, equivalence_check
    from src.turing import ram_postorder, skeleton, traverse

    passed = failed = 0
    print("\nFinal-term checks")

    def check(name: str, ok: bool, detail: str = "") -> None:
        nonlocal passed, failed
        if ok:
            passed += 1
            if verbose:
                print(f"PASS     {name}")
        else:
            failed += 1
            print(f"FAIL     {name}  {detail}")

    # 1. The twelve comparison pairs against the hand-derived sizes.
    with COMPARISON_EXPECTED.open(newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            a = (REPO_ROOT / row["Tree A"]).read_text(encoding="utf-8")
            b = (REPO_ROOT / row["Tree B"]).read_text(encoding="utf-8")
            result = compare_text(a, b)
            expected = int(row["Expected MAST size"])
            oracle = mast_bruteforce([parse(a), parse(b)])[0]
            check(f"{row['Pair']:<18} MAST {row['What it tests']}",
                  result.size == expected and oracle == expected,
                  f"expected {expected}, DP {result.size}, brute force {oracle}")

    # 2. The Turing machine visits every node of every valid tree exactly once.
    tree_files = sorted((REPO_ROOT / "data" / "trees").glob("valid/*.nwk")) + \
        sorted((REPO_ROOT / "data" / "trees").glob("boundary/*.nwk"))
    for path in tree_files:
        text = path.read_text(encoding="utf-8")
        if not is_valid(text):
            continue
        run, order, _ = traverse(text)
        nodes = parse(text).size()
        ram_order, _ = ram_postorder(text)
        check(f"{path.stem:<18} Turing machine post-order",
              run.accepted and run.halted and len(order) == nodes and sorted(order) == sorted(ram_order),
              f"accepted={run.accepted}, visits={len(order)}, nodes={nodes}, same nodes as RAM="
              f"{sorted(order) == sorted(ram_order)}")

    # 3. On invalid trees the machine's verdict matches a bracket counter.
    for path in sorted((REPO_ROOT / "data" / "trees").glob("invalid/*.nwk")):
        text = path.read_text(encoding="utf-8")
        try:
            word, _ = skeleton(tokenize(text))
        except LexicalError:
            continue
        depth, balanced = 0, True
        for symbol in word:
            depth += {"(": 1, ")": -1}.get(symbol, 0)
            balanced &= depth >= 0
        balanced &= depth == 0
        run, _, _ = traverse(text)
        check(f"{path.stem:<18} Turing machine bracket verdict", run.accepted == balanced,
              f"machine {run.accepted}, counter {balanced}")

    # 4. The automaton-built lexer and the hand-written lexer agree everywhere.
    lexer = AutomatonLexer()
    disagreements = []
    for path in sorted((REPO_ROOT / "data" / "trees").rglob("*.nwk")):
        text = path.read_text(encoding="utf-8")
        outcomes = []
        for scan in (lexer.tokenize, tokenize):
            try:
                outcomes.append([(t.kind, t.text, t.position) for t in scan(text)])
            except LexicalError as exc:
                outcomes.append(("error", exc.position))
        if outcomes[0] != outcomes[1]:
            disagreements.append(path.stem)
    check("all tree files        automaton lexer = hand lexer", not disagreements,
          ", ".join(disagreements))

    # 5. Thompson NFA, subset DFA and minimal DFA accept the same strings.
    for pattern, alphabet, length in ((r"[0-9]+(\.[0-9]+)?", list("01."), 7),
                                      (r"[a-zA-Z0-9_\-]+", list("a0_-.("), 5)):
        checked, bad = equivalence_check(pattern, alphabet, length)
        check(f"{pattern:<21} NFA = DFA = min DFA ({checked} strings)", bad == 0, f"{bad} disagreements")

    # 6. Closure constructions agree with their definitions.
    from src.closure import verify as verify_closure
    for name, checked, bad in verify_closure(6):
        check(f"closure {name:<14} vs definition ({checked} strings)", bad == 0, f"{bad} disagreements")

    # 7. The reduction: alpha(G) equals the MAST size on random graphs.
    import random as _random
    import itertools as _it
    from src.reduction import check as reduction_check
    rng = _random.Random(1972)
    consistent = 0
    for _ in range(50):
        n = rng.randint(3, 7)
        vs = [f"v{i}" for i in range(n)]
        es = [pair for pair in _it.combinations(vs, 2) if rng.random() < 0.35]
        consistent += reduction_check(vs, es)["consistent"]
    check("reduction IS <=p MAST on 50 random graphs", consistent == 50, f"{consistent}/50")

    return passed, failed


if __name__ == "__main__":
    raise SystemExit(main())
