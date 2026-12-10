"""Randomised cross-check of the MAST dynamic programme against the oracle.

    python tools/fuzz_mast.py [pairs]        (default 3000, seed 7)

Builds random rooted trees (binary nodes and polytomies of 3 and 4) over
random subsets of ten labels, and for each pair checks that
  * the DP size equals the exhaustive search size,
  * the returned leaf set has that size and really is an agreement set,
  * the reported agreement subtree is T1 restricted to that leaf set.
"""

from __future__ import annotations

import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.mast import agree_on, canonical, mast, mast_bruteforce, restrict  # noqa: E402
from src.parser import parse  # noqa: E402


def random_tree(labels: list[str], rng: random.Random) -> str:
    nodes = list(labels)
    while len(nodes) > 1:
        k = min(rng.choice([2, 2, 2, 3, 4]), len(nodes))
        rng.shuffle(nodes)
        group, nodes = nodes[:k], nodes[k:]
        nodes.append("(" + ",".join(group) + ")")
    return nodes[0] + ";" if nodes[0].startswith("(") else "(" + nodes[0] + ");"


def main() -> int:
    pairs = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
    rng = random.Random(7)
    failures = 0
    for _ in range(pairs):
        pool = list("ABCDEFGHIJ")
        a = parse(random_tree(rng.sample(pool, rng.randint(2, 9)), rng))
        b = parse(random_tree(rng.sample(pool, rng.randint(2, 9)), rng))
        result = mast(a, b)
        oracle = mast_bruteforce([a, b])[0]
        ok = (result.size == oracle and len(result.leaves) == result.size
              and (result.size <= 2 or agree_on([a, b], set(result.leaves)))
              and (result.size == 0 or canonical(restrict(a, set(result.leaves))) == result.subtree))
        if not ok:
            failures += 1
            print("FAIL", a.to_newick(), b.to_newick(), result.size, oracle)
    print(f"{pairs} random pairs, {failures} failures")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
