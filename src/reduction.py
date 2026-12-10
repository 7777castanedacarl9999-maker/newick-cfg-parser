"""A worked polynomial-time reduction: INDEPENDENT SET <=p k-TREE MAST.

Decision problems.

  INDEPENDENT-SET  Given a graph G = (V, E) and an integer t, is there a set
                   S of at least t vertices, no two joined by an edge?
                   NP-complete (Karp, 1972).

  k-TREE-MAST      Given rooted leaf-labelled trees T1..Tk over one leaf set
                   and an integer t, is there an agreement subtree with at
                   least t leaves?

Construction (polynomial in |V| + |E|). The leaves are the vertices.

  T0      the star  (v1, v2, ..., vn)
  Te      for each edge e = {u, w}: the root has the cherry (u, w) as one
          child and every other vertex as a direct child.

There are |E| + 1 trees with n leaves each, so the instance is written in
O(n * |E|) symbols.

Claim. For t >= 3: G has an independent set of size t exactly when the
trees have an agreement subtree with t leaves.

  (=>) Let S be independent, |S| = t. Restricting T0 to S gives the star on
       S. Restricting Te to S: at most one of u, w is in S, so the cherry
       collapses to a single leaf (or vanishes) and Te|S is also the star
       on S. All restrictions are equal, so S is an agreement leaf set.

  (<=) Let S agree in every tree, |S| >= 3. T0|S is the star, so every
       Te|S must be the star. If an edge {u, w} had both ends in S, then
       Te|S would contain the cluster {u, w}, which a star on >= 3 leaves
       does not have. So no edge lies inside S: S is independent.

(Any two leaves always agree, which is why the claim starts at t = 3.)

Consequence. If k-TREE-MAST were solvable in polynomial time, so would be
INDEPENDENT-SET, so k-TREE-MAST is NP-hard. It is also in NP: a leaf set
is a certificate checkable by restricting every tree and comparing cluster
sets, in time polynomial in the input. So its decision version is
NP-complete. This reduction uses an unbounded number of trees; the sharper
result that three trees of unbounded degree already suffice is Amir and
Keselman's (1997). Two trees, by contrast, are solved in O(n^2) by
src.mast: the P / NP-hard boundary of Chapter I lies between k = 2 and
k = 3.

The functions below build the trees for any graph and check the claim
against a brute-force independent-set search, so the reduction is
demonstrated by the running system rather than only argued.
"""

from __future__ import annotations

import itertools
import random

from src.mast import mast_bruteforce
from src.parser import parse


def build_trees(vertices: list[str], edges: list[tuple[str, str]]) -> list[str]:
    """The Newick trees T0, Te1, ..., Tem of the construction."""
    trees = ["(" + ",".join(vertices) + ");"]
    for u, w in edges:
        rest = [v for v in vertices if v not in (u, w)]
        trees.append("((" + u + "," + w + ")" + "".join("," + v for v in rest) + ");")
    return trees


def max_independent_set(vertices: list[str], edges: list[tuple[str, str]]) -> list[str]:
    adjacent = {frozenset(e) for e in edges}
    for size in range(len(vertices), 0, -1):
        for subset in itertools.combinations(vertices, size):
            if all(frozenset(pair) not in adjacent for pair in itertools.combinations(subset, 2)):
                return list(subset)
    return []


def check(vertices: list[str], edges: list[tuple[str, str]]) -> dict:
    trees = build_trees(vertices, edges)
    mast_size, mast_leaves, examined = mast_bruteforce([parse(t) for t in trees])
    independent = max_independent_set(vertices, edges)
    alpha = len(independent)
    # The claim covers t >= 3; below that the MAST is max(2, alpha) for n >= 2.
    expected = alpha if alpha >= 3 else min(2, len(vertices))
    return {
        "trees": trees,
        "alpha": alpha,
        "independent_set": independent,
        "mast": mast_size,
        "mast_leaves": mast_leaves,
        "subsets_examined": examined,
        "consistent": mast_size == expected,
    }


EXAMPLE_VERTICES = ["a", "b", "c", "d", "e", "f"]
EXAMPLE_EDGES = [("a", "b"), ("b", "c"), ("c", "d"), ("d", "e"), ("e", "f")]   # the path P6


def report(vertices=EXAMPLE_VERTICES, edges=EXAMPLE_EDGES, random_graphs: int = 200) -> str:
    result = check(vertices, edges)
    lines = [
        "Reduction INDEPENDENT-SET <=p k-TREE-MAST",
        "",
        f"graph G: V = {{{', '.join(vertices)}}}",
        f"         E = {{{', '.join('{' + u + ',' + w + '}' for u, w in edges)}}}",
        "",
        f"constructed instance: {len(result['trees'])} trees, {len(vertices)} leaves each",
    ]
    lines += [f"    T{i:<3}{t}" for i, t in enumerate(result["trees"])]
    lines += [
        "",
        f"maximum independent set : {{{', '.join(result['independent_set'])}}}  (alpha = {result['alpha']})",
        f"maximum agreement subtree: {{{', '.join(result['mast_leaves'])}}}  (size {result['mast']}, "
        f"{result['subsets_examined']} subsets examined)",
        f"alpha(G) = MAST size     : {'yes' if result['consistent'] else 'NO'}",
    ]
    rng = random.Random(1972)
    agree = 0
    for _ in range(random_graphs):
        n = rng.randint(3, 8)
        vs = [f"v{i}" for i in range(n)]
        es = [p for p in itertools.combinations(vs, 2) if rng.random() < 0.35]
        agree += check(vs, es)["consistent"]
    lines += [
        "",
        f"random graphs (3-8 vertices, edge probability 0.35, seed 1972): "
        f"{agree} of {random_graphs} consistent with the claim",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    print(report())
