"""Recursive-descent syntax analysis for the Newick grammar.

Each variable of the grammar is one function, so the parser can be read as a
transcription of the specification in docs/newick-grammar.md:

    Tree          -> Branch ;
    Branch        -> Subtree Length
    Subtree       -> Internal | Leaf
    Internal      -> ( BranchSet ) OptName
    Leaf          -> name
    BranchSet     -> Branch BranchSetTail        (left-factored)
    BranchSetTail -> , BranchSet | eps
    OptName       -> name | eps
    Length        -> : number | eps

BranchSet is left-factored because its two alternatives in the published
grammar both begin with Branch, so one token of lookahead cannot choose
between them. Left-factoring was preferred to a loop over commas because it
keeps one function per production, which is the property that makes the
parser inspectable as an expression of the grammar.

A parse builds the tree as it recognises it, in a single pass; there is no
second traversal.
"""

from __future__ import annotations

import sys
import threading
from dataclasses import dataclass, field

from src.lexer import (
    COLON,
    COMMA,
    LPAREN,
    NAME,
    NUMBER,
    RPAREN,
    SEMI,
    LexicalError,
    Token,
    tokenize,
)


@dataclass
class Node:
    """A node of the parse tree.

    `label` is None for an unnamed internal node. `length` is None when no
    branch length was given. Leaves have no children and always have a label.
    """

    label: str | None = None
    length: str | None = None
    children: list["Node"] = field(default_factory=list)

    @property
    def is_leaf(self) -> bool:
        return not self.children

    # Every traversal below is iterative. The parser accepts trees nesting
    # 10,000 deep, and a recursive walk over one of those exceeds the Python
    # stack even though the parse itself succeeded. A tree the parser can
    # build must be a tree these methods can read.

    def _postorder(self) -> list["Node"]:
        """Nodes with every child before its parent, built without recursion."""
        order: list[Node] = []
        stack: list[Node] = [self]
        while stack:
            node = stack.pop()
            order.append(node)
            stack.extend(node.children)
        order.reverse()
        return order

    def leaf_labels(self) -> list[str]:
        """Leaf labels from left to right."""
        labels: list[str] = []
        stack: list[Node] = [self]
        while stack:
            node = stack.pop()
            if node.is_leaf:
                if node.label is not None:
                    labels.append(node.label)
            else:
                stack.extend(reversed(node.children))
        return labels

    def size(self) -> int:
        """Number of nodes in the subtree."""
        count = 0
        stack: list[Node] = [self]
        while stack:
            node = stack.pop()
            count += 1
            stack.extend(node.children)
        return count

    def height(self) -> int:
        """Number of nodes on the longest root-to-leaf path."""
        best = 0
        stack: list[tuple[Node, int]] = [(self, 1)]
        while stack:
            node, depth = stack.pop()
            if depth > best:
                best = depth
            for child in node.children:
                stack.append((child, depth + 1))
        return best

    def render(self, indent: int = 0) -> str:
        """The parse tree as indented text."""
        lines: list[str] = []
        stack: list[tuple[Node, int]] = [(self, indent)]
        while stack:
            node, depth = stack.pop()
            name = node.label if node.label is not None else "(unnamed)"
            suffix = f" : {node.length}" if node.length is not None else ""
            kind = "leaf" if node.is_leaf else "node"
            lines.append("  " * depth + f"{kind} {name}{suffix}")
            for child in reversed(node.children):
                stack.append((child, depth + 1))
        return "\n".join(lines)

    def to_newick(self) -> str:
        """Write the node back out in Newick form, without the terminator."""
        rendered: dict[int, str] = {}
        for node in self._postorder():
            label = node.label or ""
            length = f":{node.length}" if node.length is not None else ""
            if node.is_leaf:
                rendered[id(node)] = f"{label}{length}"
            else:
                inner = ",".join(rendered[id(c)] for c in node.children)
                rendered[id(node)] = f"({inner}){label}{length}"
        return rendered[id(self)]


class SyntaxError_(Exception):
    """A structured syntax error.

    Carries the position, the token found, the tokens that would have been
    accepted, and the production under which the failure arose, so that a
    failure can be attributed to a specific rule of the specification.
    """

    def __init__(
        self,
        position: int,
        found: Token | None,
        expected: list[str],
        production: str,
    ) -> None:
        self.position = position
        self.found = found
        self.expected = expected
        self.production = production

        found_text = (
            f"{found.kind} {found.text!r}" if found is not None else "end of input"
        )
        super().__init__(
            f"syntax error at position {position}: "
            f"expected {' or '.join(expected)}, found {found_text} "
            f"[production: {production}]"
        )


class Parser:
    """A recursive-descent parser over a token stream."""

    def __init__(self, tokens: list[Token]) -> None:
        self.tokens = tokens
        self.index = 0
        self.steps = 0          # productions applied, reported in Chapter IV
        self.max_depth = 0      # deepest recursion, the stack-depth measure
        self._depth = 0

    # -- token helpers -------------------------------------------------

    @property
    def current(self) -> Token | None:
        return self.tokens[self.index] if self.index < len(self.tokens) else None

    def _position(self) -> int:
        token = self.current
        if token is not None:
            return token.position
        return self.tokens[-1].position + len(self.tokens[-1].text) if self.tokens else 0

    def _at(self, kind: str) -> bool:
        return self.current is not None and self.current.kind == kind

    def _expect(self, kind: str, production: str) -> Token:
        if not self._at(kind):
            raise SyntaxError_(self._position(), self.current, [kind], production)
        token = self.tokens[self.index]
        self.index += 1
        return token

    def _enter(self) -> None:
        self._depth += 1
        self.steps += 1
        self.max_depth = max(self.max_depth, self._depth)

    def _leave(self) -> None:
        self._depth -= 1

    # -- one function per production -----------------------------------

    def tree(self) -> Node:
        """Tree -> Branch ;"""
        self._enter()
        node = self.branch()
        self._expect(SEMI, "Tree -> Branch ;")
        if self.current is not None:
            raise SyntaxError_(
                self._position(),
                self.current,
                ["end of input"],
                "Tree -> Branch ;",
            )
        self._leave()
        return node

    def branch(self) -> Node:
        """Branch -> Subtree Length"""
        self._enter()
        node = self.subtree()
        node.length = self.length()
        self._leave()
        return node

    def subtree(self) -> Node:
        """Subtree -> Internal | Leaf"""
        self._enter()
        if self._at(LPAREN):
            node = self.internal()
        elif self._at(NAME):
            node = self.leaf()
        else:
            raise SyntaxError_(
                self._position(),
                self.current,
                [LPAREN, NAME],
                "Subtree -> Internal | Leaf",
            )
        self._leave()
        return node

    def internal(self) -> Node:
        """Internal -> ( BranchSet ) OptName"""
        self._enter()
        self._expect(LPAREN, "Internal -> ( BranchSet ) OptName")
        children = self.branch_set()
        self._expect(RPAREN, "Internal -> ( BranchSet ) OptName")
        node = Node(label=self.opt_name(), children=children)
        self._leave()
        return node

    def leaf(self) -> Node:
        """Leaf -> name

        There is no epsilon alternative: a leaf must be named. This is what
        rejects '()' and '(,)'.
        """
        self._enter()
        token = self._expect(NAME, "Leaf -> name")
        self._leave()
        return Node(label=token.text)

    def branch_set(self) -> list[Node]:
        """BranchSet -> Branch BranchSetTail"""
        self._enter()
        nodes = [self.branch()]
        nodes.extend(self.branch_set_tail())
        self._leave()
        return nodes

    def branch_set_tail(self) -> list[Node]:
        """BranchSetTail -> , BranchSet | eps"""
        self._enter()
        if self._at(COMMA):
            self.index += 1
            nodes = self.branch_set()
        else:
            nodes = []
        self._leave()
        return nodes

    def opt_name(self) -> str | None:
        """OptName -> name | eps"""
        self._enter()
        label = None
        if self._at(NAME):
            label = self.tokens[self.index].text
            self.index += 1
        self._leave()
        return label

    def length(self) -> str | None:
        """Length -> : number | eps"""
        self._enter()
        value = None
        if self._at(COLON):
            self.index += 1
            value = self._expect(NUMBER, "Length -> : number").text
        self._leave()
        return value


def _parse_tokens(tokens: list[Token]) -> tuple[Node, "Parser"]:
    parser = Parser(tokens)
    return parser.tree(), parser


def parse_detailed(text: str) -> tuple[Node, "Parser"]:
    """Parse and return both the tree and the parser that built it.

    The parser carries the step count and maximum recursion depth, which are
    reported as measurements. Anything needing those must come through here
    rather than driving a Parser directly, because the deep-stack handling
    described under `parse` lives in this path: a caterpillar of 10,000
    leaves parses here and raises RecursionError if a Parser is driven by
    hand.
    """
    tokens = tokenize(text)
    if not tokens:
        raise SyntaxError_(0, None, ["a tree"], "Tree -> Branch ;")

    needed = 8 * len(tokens) + 1000
    if needed <= sys.getrecursionlimit():
        return _parse_tokens(tokens)
    return _parse_on_deep_stack(tokens, needed)


def parse(text: str) -> Node:
    """Parse a Newick string and return its parse tree.

    Raises LexicalError for a character outside the alphabet, and
    SyntaxError_ for a well-tokenised string the grammar does not derive.

    Recursive descent uses one Python frame per production applied, so the
    recursion depth grows with the input: a caterpillar of n leaves nests n-1
    deep, and a polytomy of n children recurses n times through BranchSet.
    Both exceed CPython's default limit of 1000 frames at around a thousand
    leaves. Rather than rewriting BranchSet as a loop - which would break the
    one-function-per-production correspondence the parser is built on - deep
    inputs are parsed on a worker thread with a stack large enough to hold
    them. The depth actually reached is recorded as Parser.max_depth and is
    reported as a measurement, not hidden.
    """
    return parse_detailed(text)[0]


def _parse_on_deep_stack(
    tokens: list[Token], needed: int
) -> tuple[Node, "Parser"]:
    """Parse on a thread with a large stack, restoring the limit afterwards."""
    result: list[tuple[Node, "Parser"]] = []
    error: list[BaseException] = []

    def run() -> None:
        try:
            result.append(_parse_tokens(tokens))
        except BaseException as exc:  # re-raised on the calling thread
            error.append(exc)

    previous_limit = sys.getrecursionlimit()
    previous_stack = threading.stack_size()
    try:
        sys.setrecursionlimit(needed)
        # 8 bytes of C stack per frame is not enough once the frames hold
        # lists of children; 64 MiB comfortably covers a 10,000-leaf tree.
        threading.stack_size(max(previous_stack, 64 * 1024 * 1024))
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


def is_valid(text: str) -> bool:
    """True when `text` is in the language, False otherwise."""
    try:
        parse(text)
        return True
    except (LexicalError, SyntaxError_):
        return False


def explain(text: str) -> str:
    """Parse and describe the outcome, for the paper's screenshots."""
    try:
        node, parser = parse_detailed(text)
    except LexicalError as exc:
        return f"REJECTED (lexical analyser)\n  {exc}"
    except SyntaxError_ as exc:
        return (
            f"REJECTED (parser)\n"
            f"  position   : {exc.position}\n"
            f"  found      : "
            f"{exc.found.kind + ' ' + repr(exc.found.text) if exc.found else 'end of input'}\n"
            f"  expected   : {' or '.join(exc.expected)}\n"
            f"  production : {exc.production}"
        )
    _, parser = parse_detailed(text)
    return (
        f"ACCEPTED\n"
        f"  leaves     : {len(node.leaf_labels())}\n"
        f"  nodes      : {node.size()}\n"
        f"  height     : {node.height()}\n"
        f"  steps      : {parser.steps}\n"
        f"  max depth  : {parser.max_depth}\n"
        f"  parse tree :\n"
        + "\n".join("    " + line for line in node.render().split("\n"))
    )


if __name__ == "__main__":
    import sys
    from pathlib import Path

    if len(sys.argv) != 2:
        print("usage: python -m src.parser <newick file>")
        raise SystemExit(2)

    print(explain(Path(sys.argv[1]).read_text(encoding="utf-8")))
