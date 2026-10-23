"""The polytomy ambiguity, and the grammar that removes it.

A grammar is ambiguous when some string in its language has two distinct
parse trees. The Newick grammar's production for a list of children is the
place this arises. Written as

    BranchSet -> Branch | BranchSet , BranchSet

a node with three or more children can be grouped in more than one way: for
three children the first two may be combined first, or the last two. Both
derive the same string, so the grammar is ambiguous.

Written right-recursively as

    BranchSet -> Branch | Branch , BranchSet

only one grouping is possible: each step takes one branch and leaves the
rest, so the list is built in a single direction. That is the form the
project grammar uses, and this module exhibits both so the difference can be
shown rather than asserted.

Ambiguity is undecidable for context-free grammars in general (Hopcroft,
Motwani and Ullman, 2007), so this module demonstrates ambiguity on a
specific string rather than deciding it for a grammar.
"""

from __future__ import annotations

from dataclasses import dataclass, field

AMBIGUOUS = "BranchSet -> Branch | BranchSet , BranchSet"
RIGHT_RECURSIVE = "BranchSet -> Branch | Branch , BranchSet"


@dataclass
class ParseTree:
    """A node of a derivation tree, for display."""

    symbol: str
    children: list["ParseTree"] = field(default_factory=list)

    def render(self, prefix: str = "", last: bool = True) -> str:
        connector = "" if not prefix and last else ("`- " if last else "|- ")
        lines = [f"{prefix}{connector}{self.symbol}"]
        child_prefix = prefix + ("   " if last else "|  ")
        for i, child in enumerate(self.children):
            lines.append(
                child.render(child_prefix, i == len(self.children) - 1)
            )
        return "\n".join(lines)

    def yield_string(self) -> str:
        if not self.children:
            return self.symbol
        return " ".join(c.yield_string() for c in self.children)

    def size(self) -> int:
        return 1 + sum(c.size() for c in self.children)


def _branch(index: int) -> ParseTree:
    return ParseTree("Branch", [ParseTree(f"b{index}")])


def ambiguous_parses(children: int = 3) -> list[ParseTree]:
    """Every parse of a `children`-way list under the ambiguous production.

    With BranchSet -> BranchSet , BranchSet the list can be split at any
    comma, and each side parsed independently, so the number of parses is the
    Catalan number for that many items.
    """

    def build(lo: int, hi: int) -> list[ParseTree]:
        if lo == hi:
            return [ParseTree("BranchSet", [_branch(lo)])]
        out: list[ParseTree] = []
        for split in range(lo, hi):
            for left in build(lo, split):
                for right in build(split + 1, hi):
                    out.append(
                        ParseTree(
                            "BranchSet",
                            [left, ParseTree(","), right],
                        )
                    )
        return out

    return build(1, children)


def right_recursive_parse(children: int = 3) -> ParseTree:
    """The single parse of the same list under the right-recursive production."""

    def build(index: int) -> ParseTree:
        if index == children:
            return ParseTree("BranchSet", [_branch(index)])
        return ParseTree(
            "BranchSet",
            [_branch(index), ParseTree(","), build(index + 1)],
        )

    return build(1)


def report(children: int = 3) -> str:
    """Both grammars applied to the same list, with their parse trees."""
    parses = ambiguous_parses(children)
    single = right_recursive_parse(children)
    string = parses[0].yield_string()

    lines = [
        f"A node with {children} children, written {string!r}",
        "",
        f"--- ambiguous production: {AMBIGUOUS}",
        f"    {len(parses)} distinct parse trees",
    ]
    for i, tree in enumerate(parses, start=1):
        lines.append("")
        lines.append(f"    parse {i} ({tree.size()} nodes):")
        lines.extend("      " + l for l in tree.render().split("\n"))

    lines += [
        "",
        f"--- right-recursive production: {RIGHT_RECURSIVE}",
        "    1 parse tree",
        "",
        f"    parse 1 ({single.size()} nodes):",
    ]
    lines.extend("      " + l for l in single.render().split("\n"))

    lines += [
        "",
        "    Every parse above yields the same string, which is what makes",
        "    the first grammar ambiguous. The right-recursive form admits one",
        "    grouping only: each step takes a single branch and leaves the",
        "    rest, so the list can be built in one direction only.",
    ]
    return "\n".join(lines)


def parse_counts(up_to: int = 7) -> list[tuple[int, int]]:
    """Parses of an n-way list under the ambiguous grammar, for n up to `up_to`."""
    return [(n, len(ambiguous_parses(n))) for n in range(1, up_to + 1)]


if __name__ == "__main__":
    import sys

    children = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    print(report(children))
    print()
    print("Parses of an n-way list under the ambiguous grammar:")
    for n, count in parse_counts():
        print(f"    n = {n}: {count}")
