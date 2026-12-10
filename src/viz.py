"""Graphical state diagrams and tree drawings, written as Graphviz DOT.

The system's own code produces the diagram description: every state,
transition, accepting mark and tree edge below comes from the automaton or
tree object the rest of the system computed. Graphviz (the `dot` program)
is used only to lay the description out as a picture, the way a printer is
used to print a page. If `dot` is not installed the .dot files are still
written and can be opened in any Graphviz viewer.

    python -m src.main --viz [output folder]     (default results/final/figures)

Diagrams produced:

    lexer-dfa       the minimised lexer DFA from subset construction
    number-nfa      Thompson's eps-NFA for the NUMBER regular expression
    turing-machine  the post-order traversal machine
    pda             the single-state PDA built from the grammar
    parse-tree      the parse tree of TREE-V10
    mast-COMP-12    both comparison trees and their agreement subtree
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


def _quote(text: str) -> str:
    escaped = text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    return '"' + escaped + '"'


def _compress(symbols: set[str]) -> str:
    """Write a set of characters compactly: 0-9, a-z, A-Z ranges."""
    groups = []
    rest = set(symbols)
    for low, high, name in (("0", "9", "0-9"), ("a", "z", "a-z"), ("A", "Z", "A-Z")):
        span = {chr(c) for c in range(ord(low), ord(high) + 1)}
        if span <= rest:
            groups.append(name)
            rest -= span
    groups += sorted(rest)
    return " ".join(groups)


def dfa_dot(dfa, title: str, labels: dict[str, str] | None = None) -> str:
    labels = labels or {}
    lines = [f"digraph {_quote(title)} {{", "  rankdir=LR; node [shape=circle, fontname=Helvetica]; edge [fontname=Helvetica, fontsize=11];",
             '  start [shape=point];', f"  start -> {_quote(dfa.start)};"]
    for state in sorted(dfa.states):
        shape = "doublecircle" if state in dfa.accepting else "circle"
        text = state + ("\n" + labels[state] if state in labels else "")
        lines.append(f"  {_quote(state)} [shape={shape}, label={_quote(text)}];")
    edges: dict[tuple[str, str], set[str]] = {}
    for (source, symbol), target in dfa.transitions.items():
        edges.setdefault((source, target), set()).add(symbol)
    for (source, target), symbols in sorted(edges.items()):
        lines.append(f"  {_quote(source)} -> {_quote(target)} [label={_quote(_compress(symbols))}];")
    lines.append("}")
    return "\n".join(lines)


def nfa_dot(nfa, title: str, rankdir: str = "TB") -> str:
    from src.regex_nfa import EPS

    lines = [f"digraph {_quote(title)} {{", f"  rankdir={rankdir}; ranksep=0.2; nodesep=0.35;",
             "  node [shape=circle, fontname=Helvetica, width=0.36, height=0.36, fixedsize=true, fontsize=11];",
             "  edge [fontname=Helvetica, fontsize=10, arrowsize=0.6];",
             '  start [shape=point, width=0.08, height=0.08];', f"  start -> {nfa.start};"]
    for state in sorted(nfa.states):
        shape = "doublecircle" if state in nfa.accepting else "circle"
        lines.append(f"  {state} [shape={shape}];")
    edges: dict[tuple[int, int], set[str]] = {}
    for (source, symbol), targets in nfa.delta.items():
        for target in targets:
            edges.setdefault((source, target), set()).add("ε" if symbol == EPS else symbol)
    for (source, target), symbols in sorted(edges.items()):
        lines.append(f"  {source} -> {target} [label={_quote(_compress(symbols))}];")
    lines.append("}")
    return "\n".join(lines)


def turing_dot(machine) -> str:
    lines = ["digraph TM {", "  rankdir=LR; node [shape=circle, fontname=Helvetica]; edge [fontname=Helvetica, fontsize=11];",
             '  start [shape=point];', f"  start -> {machine.start};",
             f"  {machine.accept} [shape=doublecircle];", f"  {machine.reject} [shape=doublecircle, style=dashed];"]
    edges: dict[tuple[str, str], list[str]] = {}
    for (state, read), (target, write, move) in sorted(machine.delta.items()):
        edges.setdefault((state, target), []).append(f"{read}→{write},{'R' if move > 0 else 'L'}")
    for (state, target), labels in sorted(edges.items()):
        lines.append(f"  {state} -> {target} [label={_quote(chr(10).join(labels))}];")
    lines.append("}")
    return "\n".join(lines)


def pda_dot(pda) -> str:
    lines = ["digraph PDA {", "  rankdir=LR; node [shape=circle, fontname=Helvetica]; edge [fontname=Helvetica, fontsize=11];",
             '  start [shape=point];', f"  start -> {_quote(pda.start_state)};"]
    for state in sorted(pda.states):
        shape = "doublecircle" if state in pda.accepting else "circle"
        lines.append(f"  {_quote(state)} [shape={shape}];")
    edges: dict[tuple[str, str], list[str]] = {}
    for t in pda.transitions:
        read = "ε" if not t.read else t.read
        push = "ε" if not t.push else " ".join(t.push)
        edges.setdefault((t.state, t.next_state), []).append(f"{read}, {t.pop} / {push}")
    for (source, target), labels in sorted(edges.items()):
        lines.append(f"  {_quote(source)} -> {_quote(target)} [label={_quote(chr(10).join(labels))}, "
                     f"fontsize=9];")
    lines.append("}")
    return "\n".join(lines)


def tree_dot(trees: list[tuple[str, object]], title: str) -> str:
    """One or more trees side by side; each item is (caption, root Node)."""
    lines = [f"digraph {_quote(title)} {{", "  ordering=out; fontname=Helvetica; node [fontname=Helvetica, shape=box, style=rounded];",
             "  edge [arrowhead=none];"]
    counter = 0
    for k, (caption, root) in enumerate(trees):
        lines.append(f"  subgraph cluster_{k} {{ label={_quote(caption)}; color=grey;")
        ids: dict[int, str] = {}
        stack = [root]
        while stack:
            node = stack.pop()
            counter += 1
            ids[id(node)] = f"n{counter}"
            if node.is_leaf:
                text = node.label
                shape = "ellipse"
            else:
                text = node.label or "•"
                shape = "point" if not node.label else "box"
            length = f"\n:{node.length}" if getattr(node, "length", None) else ""
            lines.append(f"    n{counter} [label={_quote(text + length)}, shape={shape}];")
            stack.extend(reversed(node.children))
        stack = [root]
        while stack:
            node = stack.pop()
            for child in node.children:
                lines.append(f"    {ids[id(node)]} -> {ids[id(child)]};")
            stack.extend(reversed(node.children))
        lines.append("  }")
    lines.append("}")
    return "\n".join(lines)


def render(dot_text: str, stem: Path) -> list[Path]:
    """Write stem.dot, and stem.png if Graphviz is available."""
    stem.parent.mkdir(parents=True, exist_ok=True)
    dot_file = stem.with_suffix(".dot")
    dot_file.write_text(dot_text, encoding="utf-8")
    written = [dot_file]
    if shutil.which("dot"):
        png = stem.with_suffix(".png")
        subprocess.run(["dot", "-Tpng", "-Gdpi=150", str(dot_file), "-o", str(png)], check=True)
        written.append(png)
    return written


def build_all(folder: str = "results/final/figures") -> list[Path]:
    from src.cfg_to_pda import cfg_to_pda
    from src.grammar import load_grammar
    from src.mast import compare_text, restrict
    from src.parser import Node, parse
    from src.regex_nfa import thompson
    from src.subset import AutomatonLexer
    from src.turing import postorder_machine

    out = Path(folder)
    written: list[Path] = []

    lexer = AutomatonLexer()
    written += render(dfa_dot(lexer.minimal.dfa, "lexer DFA", lexer.minimal.token_of), out / "lexer-dfa")
    written += render(nfa_dot(thompson(r"[0-9]+(\.[0-9]+)?"), "NUMBER eps-NFA"), out / "number-nfa")
    written += render(turing_dot(postorder_machine()), out / "turing-machine")
    written += render(pda_dot(cfg_to_pda(load_grammar("data/grammars/newick.txt"))), out / "pda")

    text = Path("data/trees/valid/TREE-V10.nwk").read_text(encoding="utf-8")
    written += render(tree_dot([("TREE-V10: " + text.strip(), parse(text))], "parse tree"), out / "parse-tree")

    a = Path("data/trees/comparison/COMP-12A.nwk").read_text(encoding="utf-8")
    b = Path("data/trees/comparison/COMP-12B.nwk").read_text(encoding="utf-8")
    result = compare_text(a, b)
    agreement = parse(result.subtree)
    written += render(tree_dot([("COMP-12A (balanced)", parse(a)), ("COMP-12B (caterpillar)", parse(b)),
                                (f"agreement subtree, {result.size} leaves", agreement)], "MAST"),
                      out / "mast-COMP-12")
    _ = (Node, restrict)
    return written


if __name__ == "__main__":
    import sys

    for path in build_all(sys.argv[1] if len(sys.argv) > 1 else "results/final/figures"):
        print(path)
