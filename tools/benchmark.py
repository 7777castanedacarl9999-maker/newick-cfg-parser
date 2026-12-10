"""Measure the system against its theoretical bounds (Chapter IV, Final term).

    python tools/benchmark.py              # full run, writes results/final/
    python tools/benchmark.py --quick      # smaller sizes, for a smoke test

Four experiments, each compared with the bound derived in Chapter III:

  1. Lexing and parsing the 15 generated performance trees     expected O(n)
  2. Turing machine vs RAM traversal                           O(n^2) vs O(n)
  3. Two-tree MAST, balanced vs caterpillar                    expected O(n^2)
  4. Exhaustive agreement search for 2 and 3 trees             expected O(2^n)

Times are wall-clock medians of repeated runs with time.perf_counter. The
machine and Python version are written into the output, because timings are
only meaningful together with the environment that produced them. The
log-log slope of time against size estimates the polynomial degree.
"""

from __future__ import annotations

import csv
import math
import platform
import random
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.lexer import tokenize  # noqa: E402
from src.mast import compare_text, mast_bruteforce  # noqa: E402
from src.parser import parse, parse_detailed  # noqa: E402
from src.turing import ram_postorder, traverse  # noqa: E402

OUT = ROOT / "results" / "final"


def timed(function, repeats: int = 3):
    times, value = [], None
    for _ in range(repeats):
        start = time.perf_counter()
        value = function()
        times.append(time.perf_counter() - start)
    return statistics.median(times), value


def slope(points: list[tuple[float, float]]) -> float:
    """Least-squares slope of log(y) against log(x)."""
    pts = [(math.log(x), math.log(y)) for x, y in points if x > 0 and y > 0]
    if len(pts) < 2:
        return float("nan")
    mx = sum(p[0] for p in pts) / len(pts)
    my = sum(p[1] for p in pts) / len(pts)
    num = sum((x - mx) * (y - my) for x, y in pts)
    den = sum((x - mx) ** 2 for x, _ in pts)
    return num / den


def balanced(labels: list[str]) -> str:
    def build(items):
        if len(items) == 1:
            return items[0]
        mid = len(items) // 2
        return f"({build(items[:mid])},{build(items[mid:])})"
    return build(labels) + ";"


def caterpillar(labels: list[str]) -> str:
    text = labels[-1]
    for label in reversed(labels[:-1]):
        text = f"({label},{text})"
    return text + ";"


def random_tree(labels: list[str], rng: random.Random) -> str:
    nodes = list(labels)
    while len(nodes) > 1:
        rng.shuffle(nodes)
        a, b = nodes.pop(), nodes.pop()
        nodes.append(f"({a},{b})")
    return nodes[0] + ";"


def write(name: str, header: list[str], rows: list[list]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / name).open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)


def main() -> int:
    quick = "--quick" in sys.argv
    lines: list[str] = []

    def say(text: str = "") -> None:
        print(text)
        lines.append(text)

    say("Benchmark environment")
    say(f"  python   : {platform.python_version()} ({platform.python_implementation()})")
    say(f"  platform : {platform.platform()}")
    say(f"  machine  : {platform.machine()}, {platform.processor() or 'processor not reported'}")
    say(f"  date     : {time.strftime('%Y-%m-%d %H:%M')}")
    say()

    # 1. lexing and parsing -------------------------------------------------
    say("1. Lexing and parsing the generated trees (median of 3 runs)")
    say(f"   {'file':<22}{'leaves':>7}{'tokens':>8}{'lex s':>10}{'parse s':>10}{'steps':>9}{'depth':>7}")
    rows, parse_points = [], []
    sizes = [10, 100, 1000] if quick else [10, 100, 1000, 5000, 10000]
    for shape in ("BAL", "CAT", "POLY"):
        for n in sizes:
            path = ROOT / "data" / "trees" / "generated" / f"TREE-G-{shape}-{n}.nwk"
            text = path.read_text(encoding="utf-8")
            lex_time, tokens = timed(lambda: tokenize(text))
            parse_time, (node, parser) = timed(lambda: parse_detailed(text))
            rows.append([path.stem, shape, n, len(tokens), f"{lex_time:.6f}", f"{parse_time:.6f}",
                         parser.steps, parser.max_depth])
            parse_points.append((len(tokens), parse_time))
            say(f"   {path.stem:<22}{n:>7}{len(tokens):>8}{lex_time:>10.4f}{parse_time:>10.4f}"
                f"{parser.steps:>9}{parser.max_depth:>7}")
    write("parse_timing.csv", ["file", "shape", "leaves", "tokens", "lex_s", "parse_s", "parser_steps",
                               "max_depth"], rows)
    say(f"   log-log slope of parse time against tokens: {slope(parse_points):.2f}  (1.00 = linear)")
    say()

    # 2. Turing machine vs RAM --------------------------------------------------
    say("2. Turing-machine traversal vs RAM traversal")
    say(f"   {'tree':<20}{'n (tape)':>9}{'TM steps':>12}{'steps/n^2':>11}{'RAM ops':>9}{'ops/n':>7}")
    rows = []
    tm_points = {"BAL": [], "CAT": [], "POLY": []}
    tm_sizes = [10, 100, 1000] if quick else [10, 100, 1000, 2000]
    for shape in ("BAL", "CAT", "POLY"):
        for n in tm_sizes:
            labels = [f"T{i}" for i in range(1, n + 1)]
            if shape == "BAL":
                text = balanced(labels)
            elif shape == "CAT":
                text = caterpillar(labels)
            else:
                text = "(" + ",".join(labels) + ");"
            run, order, word = traverse(text, max_steps=10**9)
            _, ops = ram_postorder(text)
            m = len(word)
            rows.append([shape, n, m, run.steps, run.accepted, ops])
            tm_points[shape].append((m, run.steps))
            say(f"   {shape + '-' + str(n):<20}{m:>9}{run.steps:>12}{run.steps / m**2:>11.3f}{ops:>9}"
                f"{ops / m:>7.2f}")
    write("turing_vs_ram.csv", ["shape", "leaves", "tape_length", "tm_steps", "accepted", "ram_ops"], rows)
    for shape, points in tm_points.items():
        say(f"   log-log slope of TM steps, {shape:<4}: {slope(points):.2f}  (2.00 = quadratic)")
    say()

    # 3. two-tree MAST -----------------------------------------------------------
    say("3. Two-tree MAST (Steel-Warnow DP), balanced vs caterpillar on the same leaves")
    say(f"   {'leaves':>7}{'MAST':>6}{'table cells':>13}{'time s':>10}")
    rows, mast_points = [], []
    mast_sizes = [10, 50, 100, 250, 500] if quick else [10, 50, 100, 250, 500, 1000, 1500, 2000]
    for n in mast_sizes:
        labels = [f"T{i}" for i in range(1, n + 1)]
        a, b = balanced(labels), caterpillar(labels)
        elapsed, result = timed(lambda: compare_text(a, b), repeats=1 if n >= 1000 else 3)
        rows.append([n, result.size, result.table_cells, f"{elapsed:.6f}"])
        mast_points.append((n, elapsed))
        say(f"   {n:>7}{result.size:>6}{result.table_cells:>13}{elapsed:>10.4f}")
    write("mast_timing.csv", ["leaves", "mast_size", "table_cells", "time_s"], rows)
    say(f"   log-log slope of time against leaves: {slope([p for p in mast_points if p[0] >= 100]):.2f}"
        f"  (2.00 = quadratic; fitted on n >= 100)")
    say()

    # 4. exhaustive search, 2 vs 3 trees -------------------------------------------
    say("4. Exhaustive agreement search on random binary trees (seed 2026)")
    say(f"   {'leaves':>7}{'k':>3}{'MAST':>6}{'subsets':>10}{'brute s':>10}{'DP s (k=2)':>12}")
    rng = random.Random(2026)
    rows = []
    brute_points = []
    brute_sizes = range(6, 13) if quick else range(6, 17)
    for n in brute_sizes:
        labels = [f"T{i}" for i in range(1, n + 1)]
        texts = [random_tree(labels, rng) for _ in range(3)]
        trees = [parse(t) for t in texts]
        for k in (2, 3):
            elapsed, (size, _, examined) = timed(lambda: mast_bruteforce(trees[:k]), repeats=1)
            dp_time = ""
            if k == 2:
                dp_elapsed, dp = timed(lambda: compare_text(texts[0], texts[1]))
                assert dp.size == size, (n, dp.size, size)
                dp_time = f"{dp_elapsed:.6f}"
            rows.append([n, k, size, examined, f"{elapsed:.6f}", dp_time])
            if k == 3:
                brute_points.append((n, examined))
            say(f"   {n:>7}{k:>3}{size:>6}{examined:>10}{elapsed:>10.4f}{dp_time:>12}")
    write("exhaustive_search.csv", ["leaves", "trees", "mast_size", "subsets_examined", "brute_s",
                                    "dp_s_two_trees"], rows)
    growth = [b / a for (_, a), (_, b) in zip(brute_points, brute_points[1:]) if a]
    if growth:
        say(f"   three trees: subsets examined grow by a factor of {statistics.median(growth):.2f}"
            f" per added leaf (median; 2.00 = doubling)")
    say()

    (OUT / "benchmark-summary.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"written to {OUT.relative_to(ROOT)}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
