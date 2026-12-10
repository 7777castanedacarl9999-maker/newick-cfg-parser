"""Maximum Agreement Subtree (MAST) of two rooted Newick trees.

Given two rooted, leaf-labelled trees T1 and T2, an agreement subtree is a
tree obtained by restricting both to a common leaf subset L (delete every
leaf outside L, then suppress internal nodes left with one child) such that
the two restricted trees are identical as rooted leaf-labelled trees.
A maximum agreement subtree is one with |L| as large as possible
(Steel & Warnow, 1993; Semple & Steel, 2003).

Conventions (recorded in docs/decision-log.md):

  * Trees are ROOTED, as Chapter I fixes. Child order, branch lengths and
    internal-node labels are ignored: only the topology over leaf labels
    counts.
  * Polytomies are HARD: a node with three children asserts that none of
    them is closer to another. A resolved triple ((A,B),C) therefore does
    not agree with the star (A,B,C).
  * Leaf labels must be unique within a tree; a repeated label is an error,
    because a leaf-labelled tree is defined over a set of labels.

The algorithm is the Steel-Warnow dynamic programme over pairs of nodes.
For u in T1 and v in T2, let M(u, v) be the size of a maximum agreement
subtree of the subtrees rooted at u and v. Then

    M(u, v) = 1 or 0                      if u or v is a leaf
                                          (1 when its label lies below the other)
    M(u, v) = max(  max_{c child of u} M(c, v),
                    max_{d child of v} M(u, d),
                    W(u, v) )             otherwise

where W(u, v) is the weight of a maximum-weight bipartite matching between
the children of u and the children of v, edge (c, d) weighing M(c, d).
The first two terms drop u (or v) from the agreement; the third maps the
root of the agreement subtree onto both u and v, and the matching pairs up
the child subtrees that agree. The matching is computed with the Hungarian
(Kuhn-Munkres) algorithm, written out below rather than imported.

Nodes are processed in post-order, so every M(c, d) a pair needs is already
in the table. With n1 and n2 nodes and maximum out-degrees d1 and d2 the
running time is O(n1 * n2 * (d1 + d2) + sum over internal pairs of
matching cost), which for binary trees is O(n1 * n2) and O(n^2) overall.
The table itself takes O(n1 * n2) space.

A brute-force solver is included as an independent oracle: it tries every
subset of the common leaves from the largest down and compares restricted
cluster sets. It is exponential, works for any number of trees, and is what
the paper uses to exhibit the cost of the three-tree problem, which is
NP-hard for unbounded degree (Amir & Keselman, 1997).
"""

from __future__ import annotations

import itertools
import sys
import threading
from dataclasses import dataclass, field

from src.parser import Node, parse


class ComparisonError(Exception):
    """A tree that cannot be compared, such as one with a repeated leaf."""


# -- small tree utilities (all iterative: caterpillars nest 10,000 deep) ----


def _postorder(root: Node) -> list[Node]:
    order: list[Node] = []
    stack = [root]
    while stack:
        node = stack.pop()
        order.append(node)
        stack.extend(node.children)
    order.reverse()
    return order


def leaf_set(root: Node) -> set[str]:
    """The set of leaf labels, raising ComparisonError on a repeated label."""
    labels = root.leaf_labels()
    seen: set[str] = set()
    for label in labels:
        if label in seen:
            raise ComparisonError(
                f"leaf label {label!r} occurs more than once; a leaf-labelled "
                f"tree needs distinct labels"
            )
        seen.add(label)
    return seen


def restrict(root: Node, keep: set[str]) -> Node | None:
    """T|keep: drop leaves outside `keep`, suppress unary nodes.

    Returns a new tree of fresh Nodes holding labels only (no lengths, no
    internal labels), or None if no leaf survives.
    """
    built: dict[int, Node | None] = {}
    for node in _postorder(root):
        if node.is_leaf:
            built[id(node)] = Node(label=node.label) if node.label in keep else None
            continue
        kids = [built[id(c)] for c in node.children]
        kids = [k for k in kids if k is not None]
        if not kids:
            built[id(node)] = None
        elif len(kids) == 1:
            built[id(node)] = kids[0]          # suppress the unary node
        else:
            built[id(node)] = Node(children=kids)
    return built[id(root)]


def clusters(root: Node | None) -> set[frozenset[str]]:
    """Every cluster (leaf set below a node), singletons and root included.

    Two rooted leaf-labelled trees without unary nodes are identical exactly
    when their cluster sets are equal (Semple & Steel, 2003).
    """
    if root is None:
        return set()
    below: dict[int, frozenset[str]] = {}
    result: set[frozenset[str]] = set()
    for node in _postorder(root):
        if node.is_leaf:
            below[id(node)] = frozenset([node.label])
        else:
            below[id(node)] = frozenset().union(*(below[id(c)] for c in node.children))
        result.add(below[id(node)])
    return result


def canonical(root: Node | None) -> str:
    """A canonical Newick string: children sorted, no lengths or labels."""
    if root is None:
        return ";"
    text: dict[int, str] = {}
    for node in _postorder(root):
        if node.is_leaf:
            text[id(node)] = node.label
        else:
            text[id(node)] = "(" + ",".join(sorted(text[id(c)] for c in node.children)) + ")"
    return text[id(root)] + ";"


# -- maximum-weight bipartite matching (Hungarian algorithm) ---------------


def max_weight_matching(weights: list[list[int]]) -> tuple[int, list[tuple[int, int]]]:
    """Maximum-weight matching in a complete bipartite graph.

    `weights[i][j]` is the weight of edge (i, j); all weights are >= 0, so a
    maximum-weight matching may leave vertices unmatched at no cost. Returns
    the total weight and the matched pairs with positive weight.

    This is the O(r^2 * c) Kuhn-Munkres algorithm with potentials, run on
    negated weights so that minimising cost maximises weight. Rows are the
    smaller side; the matrix is transposed when necessary.
    """
    rows = len(weights)
    cols = len(weights[0]) if rows else 0
    if rows == 0 or cols == 0:
        return 0, []

    # Fast path: the 2x2 case is every pair of internal nodes in binary trees.
    if rows == 2 and cols == 2:
        straight = weights[0][0] + weights[1][1]
        crossed = weights[0][1] + weights[1][0]
        pairs = [(0, 0), (1, 1)] if straight >= crossed else [(0, 1), (1, 0)]
        pairs = [(i, j) for i, j in pairs if weights[i][j] > 0]
        return max(straight, crossed), pairs

    transposed = rows > cols
    if transposed:
        weights = [list(col) for col in zip(*weights)]
        rows, cols = cols, rows

    INF = float("inf")
    cost = [[-w for w in row] for row in weights]
    u = [0.0] * (rows + 1)          # row potentials
    v = [0.0] * (cols + 1)          # column potentials
    match_col = [0] * (cols + 1)    # match_col[j] = row matched to column j (1-based)
    way = [0] * (cols + 1)

    for i in range(1, rows + 1):
        match_col[0] = i
        j0 = 0
        minv = [INF] * (cols + 1)
        used = [False] * (cols + 1)
        while True:
            used[j0] = True
            i0 = match_col[j0]
            delta = INF
            j1 = 0
            for j in range(1, cols + 1):
                if not used[j]:
                    current = cost[i0 - 1][j - 1] - u[i0] - v[j]
                    if current < minv[j]:
                        minv[j] = current
                        way[j] = j0
                    if minv[j] < delta:
                        delta = minv[j]
                        j1 = j
            for j in range(cols + 1):
                if used[j]:
                    u[match_col[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if match_col[j0] == 0:
                break
        while True:                    # augment along the alternating path
            j1 = way[j0]
            match_col[j0] = match_col[j1]
            j0 = j1
            if j0 == 0:
                break

    pairs: list[tuple[int, int]] = []
    total = 0
    for j in range(1, cols + 1):
        i = match_col[j]
        if i and weights[i - 1][j - 1] > 0:
            total += weights[i - 1][j - 1]
            pairs.append((j - 1, i - 1) if transposed else (i - 1, j - 1))
    return total, sorted(pairs)


# -- the dynamic programme -------------------------------------------------


@dataclass
class MastResult:
    size: int
    leaves: list[str]
    subtree: str                       # canonical Newick of the agreement subtree
    common: list[str]
    only_in_a: list[str]
    only_in_b: list[str]
    excluded: list[str]                # common leaves not in the agreement subtree
    clusters_only_a: list[str] = field(default_factory=list)
    clusters_only_b: list[str] = field(default_factory=list)
    table_cells: int = 0               # node pairs evaluated
    matchings: int = 0                 # Hungarian runs (beyond the 2x2 fast path)

    @property
    def similarity(self) -> float:
        return self.size / len(self.common) if self.common else 0.0


class _Indexed:
    """A restricted tree with nodes numbered in post-order and leaf intervals.

    Leaves are numbered left to right, so the leaves below any node form a
    contiguous interval [lo, hi]. Whether a label lies below a node is then
    a constant-time interval test instead of a set lookup.
    """

    def __init__(self, root: Node) -> None:
        self.nodes = _postorder(root)
        index = {id(n): i for i, n in enumerate(self.nodes)}
        self.children = [[index[id(c)] for c in n.children] for n in self.nodes]
        self.label = [n.label if n.is_leaf else None for n in self.nodes]
        self.lo = [0] * len(self.nodes)
        self.hi = [0] * len(self.nodes)
        self.leaf_pos: dict[str, int] = {}
        counter = 0
        for i, node in enumerate(self.nodes):
            if node.is_leaf:
                self.lo[i] = self.hi[i] = counter
                self.leaf_pos[node.label] = counter
                counter += 1
            else:
                kids = self.children[i]
                self.lo[i] = min(self.lo[k] for k in kids)
                self.hi[i] = max(self.hi[k] for k in kids)

    def below(self, label: str, node: int) -> bool:
        pos = self.leaf_pos[label]
        return self.lo[node] <= pos <= self.hi[node]


def _fill_table(a: _Indexed, b: _Indexed) -> tuple[list[list[int]], int, int]:
    n1, n2 = len(a.nodes), len(b.nodes)
    table = [[0] * n2 for _ in range(n1)]
    matchings = 0
    for u in range(n1):
        row = table[u]
        kids_u = a.children[u]
        label_u = a.label[u]
        for v in range(n2):
            label_v = b.label[v]
            if label_u is not None:
                row[v] = 1 if b.below(label_u, v) else 0
                continue
            if label_v is not None:
                row[v] = 1 if a.below(label_v, u) else 0
                continue
            kids_v = b.children[v]
            best = 0
            for c in kids_u:
                if table[c][v] > best:
                    best = table[c][v]
            for d in kids_v:
                if row[d] > best:
                    best = row[d]
            weights = [[table[c][d] for d in kids_v] for c in kids_u]
            if not (len(kids_u) == 2 and len(kids_v) == 2):
                matchings += 1
            matched, _ = max_weight_matching(weights)
            row[v] = max(best, matched)
    return table, n1 * n2, matchings


def _traceback(a: _Indexed, b: _Indexed, table: list[list[int]], u: int, v: int) -> Node | None:
    """Rebuild one maximum agreement subtree from the filled table."""
    value = table[u][v]
    if value == 0:
        return None
    if a.label[u] is not None:
        return Node(label=a.label[u])
    if b.label[v] is not None:
        return Node(label=b.label[v])
    kids_u, kids_v = a.children[u], b.children[v]
    weights = [[table[c][d] for d in kids_v] for c in kids_u]
    matched, pairs = max_weight_matching(weights)
    if matched == value and len(pairs) >= 2:
        built = [_traceback(a, b, table, kids_u[i], kids_v[j]) for i, j in pairs]
        return Node(children=[t for t in built if t is not None])
    for c in kids_u:
        if table[c][v] == value:
            return _traceback(a, b, table, c, v)
    for d in kids_v:
        if table[u][d] == value:
            return _traceback(a, b, table, u, d)
    # value came from a matching with a single positive pair
    i, j = pairs[0]
    return _traceback(a, b, table, kids_u[i], kids_v[j])


def _on_deep_stack(function, *args):
    """Run a recursive traceback on a thread with room for deep trees."""
    result, error = [], []

    def run():
        try:
            result.append(function(*args))
        except BaseException as exc:
            error.append(exc)

    previous_limit = sys.getrecursionlimit()
    previous_stack = threading.stack_size()
    try:
        sys.setrecursionlimit(max(previous_limit, 200_000))
        threading.stack_size(256 * 1024 * 1024)
        worker = threading.Thread(target=run)
        worker.start()
        worker.join()
    finally:
        sys.setrecursionlimit(previous_limit)
        try:
            threading.stack_size(previous_stack)
        except (ValueError, RuntimeError):
            pass
    if error:
        raise error[0]
    return result[0]


def _describe(cluster: frozenset[str]) -> str:
    return "{" + ",".join(sorted(cluster)) + "}"


def mast(tree_a: Node, tree_b: Node) -> MastResult:
    """Compute a maximum agreement subtree of two parsed trees."""
    leaves_a, leaves_b = leaf_set(tree_a), leaf_set(tree_b)
    common = leaves_a & leaves_b
    result = MastResult(
        size=0, leaves=[], subtree=";", common=sorted(common),
        only_in_a=sorted(leaves_a - leaves_b), only_in_b=sorted(leaves_b - leaves_a),
        excluded=sorted(common),
    )
    if not common:
        return result

    ra, rb = restrict(tree_a, common), restrict(tree_b, common)

    # Structural difference over the shared leaves: clusters one tree has
    # and the other lacks (singletons and the root are always shared).
    ca, cb = clusters(ra), clusters(rb)
    result.clusters_only_a = sorted(_describe(c) for c in ca - cb)
    result.clusters_only_b = sorted(_describe(c) for c in cb - ca)

    a, b = _Indexed(ra), _Indexed(rb)
    table, cells, matchings = _fill_table(a, b)
    root_a, root_b = len(a.nodes) - 1, len(b.nodes) - 1
    agreement = _on_deep_stack(_traceback, a, b, table, root_a, root_b)

    leaves = sorted(agreement.leaf_labels()) if agreement else []
    result.size = table[root_a][root_b]
    result.leaves = leaves
    result.subtree = canonical(agreement)
    result.excluded = sorted(common - set(leaves))
    result.table_cells = cells
    result.matchings = matchings
    return result


def compare_text(text_a: str, text_b: str) -> MastResult:
    return mast(parse(text_a), parse(text_b))


# -- brute-force oracle, for any number of trees ---------------------------


def agree_on(trees: list[Node], subset: set[str]) -> bool:
    """True when every tree restricted to `subset` is the same rooted tree."""
    first = clusters(restrict(trees[0], subset))
    return all(clusters(restrict(t, subset)) == first for t in trees[1:])


def mast_bruteforce(trees: list[Node]) -> tuple[int, list[str], int]:
    """Exhaustive MAST for k >= 2 trees: largest agreeing leaf subset.

    Returns (size, one maximum leaf set, number of subsets examined). The
    number of subsets examined grows as 2^n in the worst case, which is the
    behaviour Chapter IV measures for the three-tree problem.
    """
    common = set.intersection(*(leaf_set(t) for t in trees))
    ordered = sorted(common)
    examined = 0
    for size in range(len(ordered), 0, -1):
        for subset in itertools.combinations(ordered, size):
            examined += 1
            if size <= 2 or agree_on(trees, set(subset)):
                return size, list(subset), examined
    return 0, [], examined


# -- report ---------------------------------------------------------------


def report(text_a: str, text_b: str, name_a: str = "A", name_b: str = "B") -> str:
    tree_a, tree_b = parse(text_a), parse(text_b)
    r = mast(tree_a, tree_b)
    lines = [
        f"Tree {name_a}: {text_a.strip()}",
        f"Tree {name_b}: {text_b.strip()}",
        "",
        "--- leaf sets",
        f"    common        : {{{', '.join(r.common)}}}  ({len(r.common)})",
        f"    only in {name_a:<6}: {{{', '.join(r.only_in_a)}}}",
        f"    only in {name_b:<6}: {{{', '.join(r.only_in_b)}}}",
        "",
        "--- structural difference over the common leaves",
        f"    clusters only in {name_a}: {', '.join(r.clusters_only_a) or 'none'}",
        f"    clusters only in {name_b}: {', '.join(r.clusters_only_b) or 'none'}",
        f"    cluster (Robinson-Foulds) difference: "
        f"{len(r.clusters_only_a) + len(r.clusters_only_b)}",
        "",
        "--- maximum agreement subtree (rooted, Steel-Warnow DP)",
        f"    size          : {r.size} of {len(r.common)} common leaves"
        f"  (similarity {r.similarity:.2f})",
        f"    leaf set      : {{{', '.join(r.leaves)}}}",
        f"    agreement tree: {r.subtree}",
        f"    unmatched     : {{{', '.join(r.excluded)}}}  (common leaves left out)",
        f"    table cells   : {r.table_cells}   Hungarian runs (pairs not both binary): {r.matchings}",
    ]
    if len(r.common) <= 16:
        size, subset, examined = mast_bruteforce([tree_a, tree_b])
        verdict = "agrees" if size == r.size else "DISAGREES"
        lines += [
            "",
            "--- brute-force check (every leaf subset, exponential)",
            f"    size {size}, subsets examined {examined}: {verdict} with the DP",
        ]
    if r.size < len(r.common) and r.size > 0:
        lines.append("    note: the agreement subtree need not be unique; this is one of maximum size")
    return "\n".join(lines)


if __name__ == "__main__":
    from pathlib import Path

    if len(sys.argv) < 3:
        print("usage: python -m src.mast <tree A file> <tree B file> [<tree C file> ...]")
        raise SystemExit(2)
    texts = [Path(p).read_text(encoding="utf-8") for p in sys.argv[1:]]
    if len(texts) == 2:
        print(report(texts[0], texts[1], Path(sys.argv[1]).stem, Path(sys.argv[2]).stem))
    else:
        trees = [parse(t) for t in texts]
        size, subset, examined = mast_bruteforce(trees)
        print(f"{len(trees)} trees: exhaustive MAST size {size}, leaf set {{{', '.join(subset)}}}, "
              f"subsets examined {examined}")
        print("(three or more trees: no polynomial algorithm is known; the problem is NP-hard "
              "for unbounded degree)")
