"""Generate every figure and measurement the progress report needs.

Run this on the machine whose results you are reporting. AutomataMemo04
requires that screenshots come from your actual running program and that
performance measurements record the hardware they were taken on, so the
numbers must be produced where you run them, not copied from elsewhere.

    python tools/make_report_evidence.py

Writes to results/figures/:

    environment.txt      the machine, OS and Python version
    fig01 .. fig15       one file per figure, to be screenshotted
    fig16-test-suite.txt the full test run
    fig17-performance.txt timing over ten trials, median reported
    test-record-full.csv the fourteen-field record for every test

Open each .txt in the editor and screenshot it. The report explains each
figure under the eight headings the memo requires.
"""

from __future__ import annotations

import platform
import statistics
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "results" / "figures"

FIGURES = [
    ("fig01-grammar", ["--grammar"]),
    ("fig02-validate-accept", ["--validate", "data/trees/valid/TREE-V10.nwk"]),
    ("fig03-validate-reject", ["--validate", "data/trees/invalid/TREE-I13.nwk"]),
    ("fig04-lexical-reject", ["--validate", "data/trees/invalid/TREE-I28.nwk"]),
    ("fig05-parse-tree", ["--tree", "data/trees/valid/TREE-V10.nwk"]),
    ("fig06-leftmost", ["--derive", "data/trees/valid/TREE-V03.nwk"]),
    ("fig07-rightmost", ["--derive", "data/trees/valid/TREE-V03.nwk", "--rightmost"]),
    ("fig08-ambiguity", ["--ambiguity", "3"]),
    ("fig09-simplify", ["--simplify"]),
    ("fig10-cnf", ["--cnf"]),
    ("fig11-gnf", ["--gnf"]),
    ("fig12-pda", ["--pda", "data/trees/valid/TREE-V02.nwk"]),
    ("fig13-dfa-min", ["--dfa", "number"]),
    ("fig14-nerode", ["--nerode", "number"]),
    ("fig15-pumping", ["--pumping", "3"]),
]

TRIALS = 10


def write_environment() -> str:
    """Record the machine, as section 3.10.5 and the memo both require."""
    lines = [
        "Measurement environment",
        "",
        f"  Python          : {platform.python_version()}",
        f"  Implementation  : {platform.python_implementation()}",
        f"  Operating system: {platform.system()} {platform.release()}",
        f"  Machine         : {platform.machine()}",
        f"  Processor       : {platform.processor() or '(not reported by the OS)'}",
        "",
        "  Fill in by hand, since Python cannot read them reliably:",
        "    Model / laptop  : ",
        "    CPU             : ",
        "    Installed RAM   : ",
        "",
        f"  Trials per measurement: {TRIALS}, median reported",
    ]
    text = "\n".join(lines)
    (OUT / "environment.txt").write_text(text + "\n", encoding="utf-8")
    return text


def run_figures() -> None:
    for name, args in FIGURES:
        target = OUT / f"{name}.txt"
        result = subprocess.run(
            [sys.executable, "-m", "src.main", *args],
            cwd=REPO,
            capture_output=True,
            text=True,
        )
        target.write_text(result.stdout + result.stderr, encoding="utf-8")
        print(f"  {name:<24} {len(result.stdout.splitlines()):>4} lines")


def run_tests() -> None:
    result = subprocess.run(
        [
            sys.executable, "-m", "tests.run_tests",
            "--record", "results/figures/test-record-full.csv",
            "--tester", "BSCS K31",
        ],
        cwd=REPO,
        capture_output=True,
        text=True,
    )
    (OUT / "fig16-test-suite.txt").write_text(
        result.stdout + result.stderr, encoding="utf-8"
    )
    for line in result.stdout.splitlines():
        if "passed" in line:
            print(f"  test suite: {line.strip()}")


def run_performance() -> None:
    sys.path.insert(0, str(REPO))
    from src.lexer import tokenize  # noqa: E402
    from src.parser import parse_detailed  # noqa: E402

    lines = [
        "Parsing performance",
        "",
        f"  {TRIALS} trials per tree, median reported, milliseconds",
        "  Hardware and software: see environment.txt",
        "",
        f"  {'tree':<22}{'leaves':>8}{'height':>8}{'tokens':>8}"
        f"{'steps':>8}{'depth':>8}{'median ms':>11}",
        "  " + "-" * 73,
    ]

    for shape in ("BAL", "CAT", "POLY"):
        for n in (10, 100, 1000, 5000, 10000):
            path = REPO / f"data/trees/generated/TREE-G-{shape}-{n}.nwk"
            if not path.exists():
                continue
            text = path.read_text(encoding="utf-8")

            timings = []
            for _ in range(TRIALS):
                started = time.perf_counter()
                node, parser = parse_detailed(text)
                timings.append((time.perf_counter() - started) * 1000)
            tokens = tokenize(text)

            lines.append(
                f"  {'TREE-G-' + shape + '-' + str(n):<22}"
                f"{len(node.leaf_labels()):>8}{node.height():>8}"
                f"{len(tokens):>8}{parser.steps:>8}{parser.max_depth:>8}"
                f"{statistics.median(timings):>11.1f}"
            )

    text = "\n".join(lines)
    (OUT / "fig17-performance.txt").write_text(text + "\n", encoding="utf-8")
    print("  fig17-performance.txt written")


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)

    print("Environment:")
    print("\n".join("  " + l for l in write_environment().split("\n")[2:8]))
    print()

    print("Figures:")
    run_figures()
    print()

    print("Tests:")
    run_tests()
    print()

    print("Performance:")
    run_performance()
    print()

    print(f"All evidence written to {OUT.relative_to(REPO)}")
    print("Open each .txt in the editor and screenshot it for the report.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
