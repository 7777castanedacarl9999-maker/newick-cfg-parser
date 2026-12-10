"""The integrated pipeline: one entry point over every stage.

    python -m src.main --validate   data/trees/valid/TREE-V01.nwk
    python -m src.main --derive     data/trees/valid/TREE-V02.nwk [--rightmost]
    python -m src.main --tree       data/trees/valid/TREE-V10.nwk
    python -m src.main --pda        data/trees/valid/TREE-V02.nwk
    python -m src.main --simplify   [grammar file]
    python -m src.main --cnf        [grammar file]
    python -m src.main --gnf        [grammar file]
    python -m src.main --grammar    [grammar file]
    python -m src.main --ambiguity  [children]
    python -m src.main --pumping    [p]
    python -m src.main --dfa        [number|name]
    python -m src.main --nerode     [number|name]
    python -m src.main --preserve   [max length]
    python -m src.main --all        data/trees/valid/TREE-V03.nwk

Final term:
    python -m src.main --regex      "[0-9]+(\\.[0-9]+)?"           regex -> NFA -> DFA -> min DFA
    python -m src.main --lexdfa     data/trees/valid/TREE-V03.nwk    automaton-built lexer vs hand lexer
    python -m src.main --compare    A.nwk B.nwk                      maximum agreement subtree
    python -m src.main --compare    A.nwk B.nwk C.nwk                three trees: exhaustive search
    python -m src.main --turing     data/trees/valid/TREE-V03.nwk    Turing-machine post-order traversal
    python -m src.main --final      A.nwk B.nwk                      validate both, traverse, compare
    python -m src.main --closure                                     CFL closure: union, concatenation, star
    python -m src.main --reduction                                   INDEPENDENT-SET <=p k-tree MAST
    python -m src.main --viz        [folder]                         state diagrams and trees (Graphviz)

Every stage writes to standard output, so a run can be captured for the
paper. `--all` runs the stages that take a tree, in pipeline order, which is
the single flow Chapter IV reports.
"""

from __future__ import annotations

import sys
from pathlib import Path

DEFAULT_GRAMMAR = "data/grammars/newick.txt"


def _read(path: str) -> str:
    return Path(path).read_text(encoding="utf-8")


def run_validate(path: str) -> int:
    from src.parser import explain, is_valid

    text = _read(path)
    print(explain(text))
    return 0 if is_valid(text) else 1


def run_derive(path: str, rightmost: bool = False) -> int:
    from src.derivation import LEFTMOST, RIGHTMOST, report

    print(report(_read(path), RIGHTMOST if rightmost else LEFTMOST))
    return 0


def run_tree(path: str) -> int:
    from src.parse_tree import report

    print(report(_read(path)))
    return 0


def run_pda(path: str, grammar_path: str = DEFAULT_GRAMMAR) -> int:
    from src.cfg_to_pda import report, token_terminals
    from src.grammar import load_grammar
    from src.lexer import tokenize

    tokens = token_terminals(tokenize(_read(path)))
    print(report(load_grammar(grammar_path), tokens))
    return 0


def run_grammar(grammar_path: str = DEFAULT_GRAMMAR) -> int:
    from src.grammar import load_grammar

    print(load_grammar(grammar_path).describe())
    return 0


def run_simplify(grammar_path: str = DEFAULT_GRAMMAR) -> int:
    from src.grammar import load_grammar
    from src.simplify import report

    print(report(load_grammar(grammar_path)))
    return 0


def run_cnf(grammar_path: str = DEFAULT_GRAMMAR) -> int:
    from src.cnf import report
    from src.grammar import load_grammar

    print(report(load_grammar(grammar_path)))
    return 0


def run_gnf(grammar_path: str = DEFAULT_GRAMMAR) -> int:
    from src.gnf import GreibachLimitExceeded, report
    from src.grammar import load_grammar

    try:
        print(report(load_grammar(grammar_path)))
    except GreibachLimitExceeded as exc:
        print(f"Greibach conversion not completed: {exc}")
        return 1
    return 0


def run_ambiguity(children: int = 3) -> int:
    from src.ambiguity import parse_counts, report

    print(report(children))
    print()
    print("Parses of an n-way list under the ambiguous grammar:")
    for n, count in parse_counts():
        print(f"    n = {n}: {count}")
    return 0


def run_pumping(p: int = 3) -> int:
    from src.pumping import decomposition_table, report

    print(report(p))
    print()
    print("Across several pumping lengths:")
    print(f"    {'p':>3}{'decompositions':>17}{'survivors':>12}")
    for value, total, survivors in decomposition_table():
        print(f"    {value:>3}{total:>17}{survivors:>12}")
    return 0


def run_dfa(which: str = "number") -> int:
    from src.dfa_min import name_dfa, number_dfa, report

    dfa = number_dfa() if which == "number" else name_dfa()
    print(f"Token automaton: {which}")
    print()
    print(report(dfa))
    return 0


def run_nerode(which: str = "number") -> int:
    from src.dfa_min import name_dfa, number_dfa
    from src.nerode import newick_prefix_classes, report

    dfa = number_dfa() if which == "number" else name_dfa()
    sample = ["0", "1", "."] if which == "number" else ["a", "0", "_"]
    print(f"Token automaton: {which}")
    print()
    print(report(dfa, sample, 3))
    print()
    print("Distinguishable prefixes of the Newick language:")
    for prefix, suffix in newick_prefix_classes():
        print(f"    {prefix!r:<10} completed by {suffix!r}")
    return 0


def run_preserve(max_length: int = 5, grammar_path: str = DEFAULT_GRAMMAR) -> int:
    import time

    from src.cnf import to_chomsky_normal_form
    from src.cyk import check_language_preservation, report
    from src.gnf import GreibachLimitExceeded, to_greibach_normal_form
    from src.grammar import load_grammar
    from src.simplify import simplify

    original = load_grammar(grammar_path)
    simplified, _ = simplify(original)
    grammars = {
        "original": original,
        "simplified": simplified,
        "cnf": to_chomsky_normal_form(original),
    }
    try:
        grammars["gnf"] = to_greibach_normal_form(original)
    except GreibachLimitExceeded as exc:
        print(f"note: Greibach form omitted, {exc}")
        print()

    started = time.time()
    result = check_language_preservation(
        grammars, sorted(original.terminals), max_length
    )
    print(report(result))
    print(f"\nelapsed: {time.time() - started:.1f} s")
    return 1 if result["disagreements"] else 0


def run_all(path: str) -> int:
    """Every stage that takes a tree, in pipeline order."""
    from src.parser import is_valid

    text = _read(path)
    sections = [
        ("1. GRAMMAR", lambda: run_grammar()),
        ("2. LEXICAL ANALYSIS AND PARSING", lambda: run_validate(path)),
    ]
    if is_valid(text):
        sections += [
            ("3. PARSE TREE", lambda: run_tree(path)),
            ("4. LEFTMOST DERIVATION", lambda: run_derive(path, False)),
            ("5. RIGHTMOST DERIVATION", lambda: run_derive(path, True)),
            ("6. PUSHDOWN AUTOMATON", lambda: run_pda(path)),
        ]
    sections += [
        ("7. GRAMMAR SIMPLIFICATION", lambda: run_simplify()),
        ("8. CHOMSKY NORMAL FORM", lambda: run_cnf()),
        ("9. GREIBACH NORMAL FORM", lambda: run_gnf()),
    ]

    for title, action in sections:
        print()
        print("=" * 72)
        print(f"  {title}")
        print("=" * 72)
        print()
        action()
    return 0


def run_regex(pattern: str) -> int:
    from src.regex_nfa import RegexError
    from src.subset import report_regex

    try:
        print(report_regex(pattern, ["", "1", "1.5", "1.", ".5", "12.34", "A", "A_1-b", "a.b"]))
    except RegexError as exc:
        print(exc)
        return 1
    return 0


def run_lexdfa(path: str | None) -> int:
    from src.lexer import LexicalError, describe, tokenize
    from src.subset import AutomatonLexer, subset_table

    lexer = AutomatonLexer()
    print("Token regular expressions (highest priority first):")
    from src.subset import TOKEN_SPECS
    for kind, pattern in TOKEN_SPECS:
        print(f"    {kind:<7} {pattern}")
    print()
    print(f"combined eps-NFA states : {len(lexer.nfa.states)}")
    print(f"subset-construction DFA : {len(lexer.dfa.states)} states")
    print(f"minimised DFA           : {len(lexer.minimal.dfa.states)} states")
    print()
    print("Accepting states of the minimised DFA:")
    for state, kind in sorted(lexer.minimal.token_of.items()):
        print(f"    {state:<4} accepts {kind}")
    if path is None:
        return 0
    text = _read(path)
    print()
    print(f"input: {text.strip()}")
    results = []
    for name, scan in (("automaton lexer", lexer.tokenize), ("hand lexer", tokenize)):
        try:
            tokens = scan(text)
            results.append([(t.kind, t.text, t.position) for t in tokens])
            print(f"  {name:<16}: {describe(tokens)}")
        except LexicalError as exc:
            results.append(("error", exc.position))
            print(f"  {name:<16}: {exc}")
    print(f"  agree: {'yes' if results[0] == results[1] else 'NO'}")
    return 0 if results[0] == results[1] else 1


def run_compare(paths: list[str]) -> int:
    from src.mast import mast_bruteforce, report
    from src.parser import parse

    if len(paths) < 2:
        raise ValueError("expected two or more newick files")
    texts = [_read(p) for p in paths]
    if len(texts) == 2:
        print(report(texts[0], texts[1], Path(paths[0]).stem, Path(paths[1]).stem))
        return 0
    import time

    trees = [parse(t) for t in texts]
    start = time.perf_counter()
    size, subset, examined = mast_bruteforce(trees)
    elapsed = time.perf_counter() - start
    for p, t in zip(paths, texts):
        print(f"Tree {Path(p).stem}: {t.strip()}")
    print()
    print(f"{len(trees)} trees: exhaustive agreement search")
    print(f"    MAST size {size}, leaf set {{{', '.join(subset)}}}")
    print(f"    leaf subsets examined: {examined}   time: {elapsed:.4f} s")
    print("    For three or more trees of unbounded degree the problem is NP-hard")
    print("    (Amir & Keselman, 1997), so no polynomial algorithm is used here.")
    return 0


def run_turing(path: str) -> int:
    from src.turing import report

    print(report(_read(path)))
    return 0


def run_final(paths: list[str]) -> int:
    """Validate two trees, traverse them on the Turing machine, compare them."""
    if len(paths) != 2:
        raise ValueError("expected two newick files")
    from src.parser import is_valid

    for path in paths:
        print("=" * 72)
        print(f"  VALIDATE {path}")
        print("=" * 72)
        run_validate(path)
        print()
    if not all(is_valid(_read(p)) for p in paths):
        print("Comparison needs two valid trees.")
        return 1
    for path in paths:
        print("=" * 72)
        print(f"  TURING-MACHINE TRAVERSAL {path}")
        print("=" * 72)
        from src.turing import report

        print(report(_read(path), show=12))
        print()
    print("=" * 72)
    print("  COMPARISON")
    print("=" * 72)
    return run_compare(paths)


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__)
        return 2

    command = argv[1]
    rest = [a for a in argv[2:] if not a.startswith("--")]
    flags = {a for a in argv[2:] if a.startswith("--")}
    first = rest[0] if rest else None

    try:
        if command == "--validate":
            return run_validate(first or _require("a newick file"))
        if command == "--derive":
            return run_derive(first or _require("a newick file"),
                              "--rightmost" in flags)
        if command == "--tree":
            return run_tree(first or _require("a newick file"))
        if command == "--pda":
            return run_pda(first or _require("a newick file"))
        if command == "--all":
            return run_all(first or _require("a newick file"))
        if command == "--grammar":
            return run_grammar(first or DEFAULT_GRAMMAR)
        if command == "--simplify":
            return run_simplify(first or DEFAULT_GRAMMAR)
        if command == "--cnf":
            return run_cnf(first or DEFAULT_GRAMMAR)
        if command == "--gnf":
            return run_gnf(first or DEFAULT_GRAMMAR)
        if command == "--ambiguity":
            return run_ambiguity(int(first) if first else 3)
        if command == "--pumping":
            return run_pumping(int(first) if first else 3)
        if command == "--dfa":
            return run_dfa(first or "number")
        if command == "--nerode":
            return run_nerode(first or "number")
        if command == "--regex":
            return run_regex(first or r"[0-9]+(\.[0-9]+)?")
        if command == "--lexdfa":
            return run_lexdfa(first)
        if command == "--compare":
            return run_compare(rest)
        if command == "--turing":
            return run_turing(first or _require("a newick file"))
        if command == "--final":
            return run_final(rest)
        if command == "--closure":
            from src.closure import report as closure_report

            print(closure_report())
            return 0
        if command == "--reduction":
            from src.reduction import report as reduction_report

            print(reduction_report())
            return 0
        if command == "--viz":
            from src.viz import build_all

            for path in build_all(first or "results/final/figures"):
                print(path)
            return 0
        if command == "--preserve":
            return run_preserve(int(first) if first else 5)
    except FileNotFoundError as exc:
        print(f"file not found: {exc.filename}")
        return 2
    except ValueError as exc:
        print(f"bad argument: {exc}")
        return 2

    print(f"unknown command: {command}")
    print(__doc__)
    return 2


def _require(what: str):
    raise ValueError(f"expected {what}")


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
