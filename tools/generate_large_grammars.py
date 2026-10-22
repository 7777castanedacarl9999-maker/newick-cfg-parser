"""Generate the two large grammar files the Dataset Requirements call for.

Section 3 asks for two generated grammars of 100 or more productions, used to
measure how the simplification, CNF and GNF stages scale with grammar size.
Both are written from a fixed seed, so re-running this script reproduces the
same files byte for byte.

    python tools/generate_large_grammars.py

GRAM-L01 is already in Chomsky Normal Form: every production is either two
variables or a single terminal. The CNF converter should leave it unchanged,
which makes it a check on the converter as well as a size benchmark.

GRAM-L02 has mixed right-hand sides of one to four symbols, plus a handful of
unit and epsilon productions, so every simplification stage has real work to do.
"""

from __future__ import annotations

import random
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = REPO_ROOT / "data" / "grammars"

SEED = 20261022
TERMINALS = ["a", "b", "c", "d"]


def variables(count: int) -> list[str]:
    """V01 … Vnn, plus S as the start variable."""
    return ["S"] + [f"V{i:02d}" for i in range(1, count)]


def build_cnf(rng: random.Random, var_count: int, target: int) -> list[str]:
    """Productions in Chomsky Normal Form: A -> B C, or A -> a."""
    vs = variables(var_count)
    lines: list[str] = []

    # Every variable needs at least one terminal production, or the grammar
    # generates nothing and the useless-symbol stage strips the whole thing.
    for v in vs:
        lines.append(f"{v} -> {rng.choice(TERMINALS)}")

    while len(lines) < target:
        left = rng.choice(vs)
        right = f"{rng.choice(vs)} {rng.choice(vs)}"
        lines.append(f"{left} -> {right}")

    # The start variable must come first: the loader reads it from line one.
    lines.sort(key=lambda line: (not line.startswith("S ->"), line))
    return lines


def build_mixed(rng: random.Random, var_count: int, target: int) -> list[str]:
    """Varied right-hand sides, including unit and epsilon productions."""
    vs = variables(var_count)
    lines: list[str] = []

    for v in vs:
        lines.append(f"{v} -> {rng.choice(TERMINALS)}")

    while len(lines) < target:
        left = rng.choice(vs)
        roll = rng.random()

        if roll < 0.10:
            # Unit production, for the unit-elimination stage.
            right = rng.choice([v for v in vs if v != left])
        elif roll < 0.18:
            # Epsilon production, for the nullable stage. 'eps' is the reserved
            # empty-string marker; see docs/grammar-file-format.md.
            right = "eps"
        else:
            symbols = [
                rng.choice(vs) if rng.random() < 0.6 else rng.choice(TERMINALS)
                for _ in range(rng.randint(1, 4))
            ]
            right = " ".join(symbols)

        lines.append(f"{left} -> {right}")

    lines.sort(key=lambda line: (not line.startswith("S ->"), line))
    return lines


def write(path: Path, lines: list[str]) -> None:
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{path.relative_to(REPO_ROOT)}: {len(lines)} productions")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # A separate Random per file, so changing one does not shift the other.
    write(OUT_DIR / "GRAM-L01.txt", build_cnf(random.Random(SEED), 20, 120))
    write(OUT_DIR / "GRAM-L02.txt", build_mixed(random.Random(SEED + 1), 25, 150))


if __name__ == "__main__":
    main()
