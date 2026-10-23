"""Parse-tree construction and display.

The tree itself is built by the parser, in the same pass as recognition; this
module presents it. Four renderings are offered, because they answer
different questions:

    indented    the structure, one node per line
    bracket     the tree written back out in Newick form
    grammar     the derivation tree, with the grammar variable at each node
    measures    the quantities Chapter IV reports about a parse tree

The grammar rendering is the one that shows the parser as an expression of
the specification: each internal node carries the production applied there.
"""

from __future__ import annotations

from src.parser import Node, Parser, parse
from src.lexer import tokenize


def indented(node: Node) -> str:
    """The structure, one node per line."""
    return node.render()


def bracket(node: Node) -> str:
    """The tree in Newick form, with its terminator."""
    return node.to_newick() + ";"


def grammar_tree(node: Node) -> str:
    """The derivation tree, labelled with the production applied at each node."""
    lines: list[str] = []

    def walk(current: Node, prefix: str, last: bool) -> None:
        connector = "" if not prefix and last else ("`- " if last else "|- ")
        if current.is_leaf:
            label = "Leaf -> name"
            detail = f"   [{current.label}]"
        else:
            if current.label is None:
                label = "Internal -> ( BranchSet )"
            else:
                label = "Internal -> ( BranchSet ) OptName"
            detail = f"   [{len(current.children)} children]"
        if current.length is not None:
            detail += f"  Length -> : number  [{current.length}]"

        lines.append(f"{prefix}{connector}{label}{detail}")
        child_prefix = prefix + ("   " if last else "|  ")
        for i, child in enumerate(current.children):
            walk(child, child_prefix, i == len(current.children) - 1)

    walk(node, "", True)
    return "\n".join(lines)


def measures(text: str) -> dict:
    """The quantities Chapter IV reports about a parse."""
    tokens = tokenize(text)
    parser = Parser(tokens)
    node = parser.tree()
    return {
        "input length": len(text.strip()),
        "tokens": len(tokens),
        "nodes": node.size(),
        "leaves": len(node.leaf_labels()),
        "height": node.height(),
        "parsing steps": parser.steps,
        "maximum depth": parser.max_depth,
    }


def report(text: str) -> str:
    """Every rendering of one parse, with its measurements."""
    node = parse(text)
    stats = measures(text)

    lines = [
        f"input: {text.strip()}",
        "",
        "--- parse tree, indented",
        "\n".join("    " + l for l in indented(node).split("\n")),
        "",
        "--- derivation tree, by production",
        "\n".join("    " + l for l in grammar_tree(node).split("\n")),
        "",
        "--- written back out",
        f"    {bracket(node)}",
        "",
        "--- measurements",
    ]
    width = max(len(k) for k in stats)
    for key, value in stats.items():
        lines.append(f"    {key:<{width}}  {value}")

    rebuilt = bracket(node)
    lines.append("")
    lines.append(
        f"--- round trip: "
        f"{'identical parse' if parse(rebuilt).leaf_labels() == node.leaf_labels() else 'DIFFERS'}"
    )
    return "\n".join(lines)


if __name__ == "__main__":
    import sys
    from pathlib import Path

    if len(sys.argv) != 2:
        print("usage: python -m src.parse_tree <newick file>")
        raise SystemExit(2)

    print(report(Path(sys.argv[1]).read_text(encoding="utf-8")))
