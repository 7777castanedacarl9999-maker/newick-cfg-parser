"""Leftmost and rightmost derivations for an accepted string.

A derivation is the sequence of sentential forms leading from the start
variable to the input. At each step one variable is replaced by the
right-hand side of one of its productions: the leftmost variable in a
leftmost derivation, the rightmost in a rightmost one.

Both are read off the parse tree rather than searched for. The tree already
records which production was applied at each node, so a pre-order traversal
expanding children left to right gives the leftmost derivation, and the same
traversal taking children right to left gives the rightmost. Searching for a
derivation would risk reporting one the parser did not actually use.

Definitions follow Sipser (2013).
"""

from __future__ import annotations

from src.parser import Node, parse

LEFTMOST = "leftmost"
RIGHTMOST = "rightmost"


def _applied_production(node: Node) -> tuple[str, tuple[str, ...]]:
    """The production the parser applied at `node`, as (variable, right side).

    The parse tree records structure rather than the grammar variables that
    produced it, so the production is recovered from the node's shape: a leaf
    came from Leaf -> name, an internal node from Internal -> ( BranchSet )
    OptName with the name present or absent.
    """
    if node.is_leaf:
        return ("Leaf", ("name",))
    if node.label is None:
        return ("Internal", ("(", "BranchSet", ")"))
    return ("Internal", ("(", "BranchSet", ")", "name"))


def _expand(node: Node) -> list[str]:
    """The terminals this node yields, in order."""
    out: list[str] = []
    stack = [node]
    while stack:
        current = stack.pop()
        if current.is_leaf:
            out.append("name")
            if current.length is not None:
                out.extend([":", "number"])
        else:
            # ( BranchSet ) OptName Length
            pieces: list[str] = ["("]
            for i, child in enumerate(current.children):
                if i:
                    pieces.append(",")
                pieces.append(f"<{id(child)}>")
            pieces.append(")")
            if current.label is not None:
                pieces.append("name")
            if current.length is not None:
                pieces.extend([":", "number"])
            # placeholder expansion is handled by the caller
            out.extend(pieces)
    return out


def terminals_of(node: Node) -> list[str]:
    """The token classes this subtree derives, left to right."""
    out: list[str] = []

    def walk(current: Node) -> None:
        if current.is_leaf:
            out.append("name")
        else:
            out.append("(")
            for i, child in enumerate(current.children):
                if i:
                    out.append(",")
                walk(child)
            out.append(")")
            if current.label is not None:
                out.append("name")
        if current.length is not None:
            out.extend([":", "number"])

    walk(node)
    return out


def derive(text: str, order: str = LEFTMOST) -> list[tuple[str, list[str]]]:
    """The derivation of `text`, as a list of (production applied, sentential form).

    The first entry is the start variable with no production yet applied; the
    last is the input itself.
    """
    root = parse(text)

    # A sentential form is a list of symbols; variables are recorded as
    # (variable name, the node that will expand it) so the right production
    # can be applied when its turn comes.
    form: list = [("Tree", root)]
    steps: list[tuple[str, list[str]]] = [("", _render(form))]

    while True:
        index = _next_variable(form, order)
        if index is None:
            break
        name, node = form[index]
        production, replacement = _expansion(name, node)
        form = form[:index] + replacement + form[index + 1 :]
        steps.append((production, _render(form)))

    return steps


def _next_variable(form: list, order: str) -> int | None:
    """The index of the variable to expand next, or None when none remain."""
    indices = [i for i, s in enumerate(form) if isinstance(s, tuple)]
    if not indices:
        return None
    return indices[0] if order == LEFTMOST else indices[-1]


def _expansion(name: str, node) -> tuple[str, list]:
    """The production applied to `name`, and the symbols replacing it."""
    if name == "Tree":
        return "Tree -> Branch ;", [("Branch", node), ";"]

    if name == "Branch":
        if node.length is None:
            return "Branch -> Subtree Length", [("Subtree", node), ("Length", node)]
        return "Branch -> Subtree Length", [("Subtree", node), ("Length", node)]

    if name == "Subtree":
        if node.is_leaf:
            return "Subtree -> Leaf", [("Leaf", node)]
        return "Subtree -> Internal", [("Internal", node)]

    if name == "Leaf":
        return "Leaf -> name", ["name"]

    if name == "Internal":
        symbols: list = ["(", ("BranchSet", node.children), ")", ("OptName", node)]
        return "Internal -> ( BranchSet ) OptName", symbols

    if name == "BranchSet":
        children = node
        if len(children) == 1:
            return "BranchSet -> Branch", [("Branch", children[0])]
        return (
            "BranchSet -> Branch , BranchSet",
            [("Branch", children[0]), ",", ("BranchSet", children[1:])],
        )

    if name == "OptName":
        if node.label is None:
            return "OptName -> eps", []
        return "OptName -> name", ["name"]

    if name == "Length":
        if node.length is None:
            return "Length -> eps", []
        return "Length -> : number", [":", "number"]

    raise ValueError(f"no expansion for {name!r}")


def _render(form: list) -> list[str]:
    """A sentential form as a list of printable symbols."""
    return [s[0] if isinstance(s, tuple) else s for s in form]


def report(text: str, order: str = LEFTMOST) -> str:
    """A derivation printed one step per line."""
    steps = derive(text, order)
    width = max(len(p) for p, _ in steps)
    lines = [f"{order} derivation of {text.strip()!r}", ""]
    for i, (production, form) in enumerate(steps):
        applied = production or "(start)"
        lines.append(f"  {i:>3}  {applied:<{width}}   {' '.join(form)}")
    lines.append("")
    lines.append(f"  {len(steps) - 1} steps")
    return "\n".join(lines)


if __name__ == "__main__":
    import sys
    from pathlib import Path

    if len(sys.argv) not in (2, 3):
        print("usage: python -m src.derivation <newick file> [leftmost|rightmost]")
        raise SystemExit(2)

    order = sys.argv[2] if len(sys.argv) == 3 else LEFTMOST
    print(report(Path(sys.argv[1]).read_text(encoding="utf-8"), order))
