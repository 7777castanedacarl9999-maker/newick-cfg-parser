"""A single-tape Turing machine that traverses a Newick tree in post-order.

The machine is the seven-tuple M = (Q, Sigma, Gamma, delta, q0, q_accept,
q_reject) (Turing, 1936; Sipser, 2013). A general simulator runs any machine
given as a transition table and records every instantaneous description
(ID): the tape, the head position and the state.

The machine defined here works on the *bracket skeleton* of a parsed tree.
The token stream is reduced to three input symbols:

    (   an opening parenthesis           (a clade begins)
    )   a closing parenthesis            (a clade ends)
    a   a leaf name                      (a leaf)

Internal names, branch lengths, commas, colons and the terminator carry no
structure and are dropped; the pushdown automaton has already checked them.
So ((A,B),C); becomes ((aa)a).

Algorithm (the classic crossing-off method):

    q0  scan right for the first unmarked ')'.            On ')': mark it, turn left.
        On reaching the blank after the input, go to q2.
    q1  scan left to the nearest unmarked '('. Every unmarked 'a' passed on
        the way is a leaf child of this clade: mark it (VISIT leaf).
        On '(': mark it (VISIT internal node) and resume q0.
        On reaching the blank before the input: reject (an unmatched ')').
    q2  scan left over the whole tape. An unmarked '(' is unmatched: reject.
        An unmarked 'a' is a leaf outside every clade (the one-leaf tree): VISIT it.
        On reaching the left blank: accept.

Each ')' is matched with its own '(' because every clade nested inside has
already been crossed off when the scan reaches it. The order in which the
machine marks symbols is therefore a post-order traversal of the tree: all
the children of a clade are visited (right to left) before the clade itself,
and inner clades are finished before outer ones. This is the depth-first
traversal the Final-term objective asks to be simulated on a Turing machine.

Halting. On an input of length n the machine always halts: every pass of
q0 and q1 either marks a ')' or moves into q2, so there are at most n/2 + 1
passes, each of at most 2n + 2 moves, giving fewer than (n + 2)^2 steps.
This bound is what separates the system from the halting problem: the
problem is undecidable for arbitrary machines (Turing, 1936), but for this
particular machine termination is proved. The simulator still carries a step
limit as a guard, and reports when the limit, not the machine, stopped a run.

Cost. The single tape forces the back-and-forth scanning, so the machine
takes Theta(n^2) steps on deeply nested input (a caterpillar) where the
random-access traversal in `ram_postorder` takes Theta(n) unit operations.
Both are polynomial, so the problem stays in P under either model; the gap
is the familiar polynomial overhead of simulating a RAM on one tape.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from src.lexer import LPAREN, NAME, RPAREN, Token, tokenize

BLANK = "_"
LEFT, RIGHT = -1, +1


@dataclass
class TuringMachine:
    """M = (Q, Sigma, Gamma, delta, q0, q_accept, q_reject)."""

    states: set[str]
    input_alphabet: set[str]
    tape_alphabet: set[str]
    delta: dict[tuple[str, str], tuple[str, str, int]]
    start: str
    accept: str
    reject: str

    def describe(self) -> str:
        lines = [
            "M = (Q, Sigma, Gamma, delta, q0, q_accept, q_reject)",
            f"  Q        = {{ {', '.join(sorted(self.states))} }}",
            f"  Sigma    = {{ {', '.join(sorted(self.input_alphabet))} }}",
            f"  Gamma    = {{ {', '.join(sorted(self.tape_alphabet))} }}   ({BLANK} is the blank)",
            f"  q0       = {self.start}",
            f"  q_accept = {self.accept}",
            f"  q_reject = {self.reject}",
            "  delta (state, read) -> (state, write, move):",
        ]
        for (state, read), (target, write, move) in sorted(self.delta.items()):
            arrow = "R" if move == RIGHT else "L"
            lines.append(f"    ({state}, {read}) -> ({target}, {write}, {arrow})")
        return "\n".join(lines)


@dataclass
class Run:
    accepted: bool
    halted: bool                       # False only if the step limit stopped it
    steps: int
    final_state: str
    visits: list[tuple[int, str]]      # (tape position, symbol) in marking order
    trace: list[str] = field(default_factory=list)


def _id(tape: dict[int, str], head: int, state: str, low: int, high: int) -> str:
    """An instantaneous description u q v: the state is written before the
    symbol under the head."""
    cells = [tape.get(i, BLANK) for i in range(low, high + 1)]
    position = head - low
    left = "".join(cells[:position])
    right = "".join(cells[position:]) or BLANK
    return f"{left} [{state}] {right}"


def simulate(
    machine: TuringMachine,
    word: str,
    max_steps: int = 10_000_000,
    keep_trace: int = 0,
) -> Run:
    """Run `machine` on `word` and record what it does.

    `keep_trace` IDs are kept from the start of the run. The tape is a
    dictionary, so it is unbounded in both directions as the model requires.
    """
    tape = {i: symbol for i, symbol in enumerate(word)}
    head, state, steps = 0, machine.start, 0
    low, high = -1, max(len(word), 1)
    visits: list[tuple[int, str]] = []
    trace: list[str] = []
    if keep_trace:
        trace.append(_id(tape, head, state, low, high))

    while state not in (machine.accept, machine.reject):
        if steps >= max_steps:
            return Run(False, False, steps, state, visits, trace)
        read = tape.get(head, BLANK)
        key = (state, read)
        if key not in machine.delta:   # no move defined: halt and reject
            state = machine.reject
            break
        target, write, move = machine.delta[key]
        if write != read and write == MARK:
            visits.append((head, read))
        tape[head] = write
        head += move
        state = target
        steps += 1
        low, high = min(low, head), max(high, head)
        if len(trace) < keep_trace:
            trace.append(_id(tape, head, state, low, high))

    return Run(state == machine.accept, True, steps, state, visits, trace)


# -- the post-order traversal machine -------------------------------------

MARK = "X"


def postorder_machine() -> TuringMachine:
    delta: dict[tuple[str, str], tuple[str, str, int]] = {}
    # q0: find the first unmarked ')'
    for s in ("(", "a", MARK):
        delta[("q0", s)] = ("q0", s, RIGHT)
    delta[("q0", ")")] = ("q1", MARK, LEFT)
    delta[("q0", BLANK)] = ("q2", BLANK, LEFT)
    # q1: back to its '(' marking the leaves passed
    delta[("q1", MARK)] = ("q1", MARK, LEFT)
    delta[("q1", "a")] = ("q1", MARK, LEFT)
    delta[("q1", "(")] = ("q0", MARK, RIGHT)
    delta[("q1", BLANK)] = ("q_reject", BLANK, RIGHT)
    # q2: final check right to left
    delta[("q2", MARK)] = ("q2", MARK, LEFT)
    delta[("q2", "a")] = ("q2", MARK, LEFT)
    delta[("q2", "(")] = ("q_reject", "(", RIGHT)
    delta[("q2", BLANK)] = ("q_accept", BLANK, RIGHT)
    return TuringMachine(
        states={"q0", "q1", "q2", "q_accept", "q_reject"},
        input_alphabet={"(", ")", "a"},
        tape_alphabet={"(", ")", "a", MARK, BLANK},
        delta=delta,
        start="q0",
        accept="q_accept",
        reject="q_reject",
    )


def skeleton(tokens: list[Token]) -> tuple[str, list[Token | None]]:
    """Reduce a token stream to the machine's input word.

    Returns the word and, for each tape cell, the token it came from, so the
    machine's visits can be reported by leaf name. A NAME is a leaf exactly
    when it does not follow ')' (after ')' a NAME is an internal label).
    """
    word: list[str] = []
    origin: list[Token | None] = []
    previous = None
    for token in tokens:
        if token.kind == LPAREN:
            word.append("("); origin.append(token)
        elif token.kind == RPAREN:
            word.append(")"); origin.append(token)
        elif token.kind == NAME and previous != RPAREN and previous != "COLON":
            word.append("a"); origin.append(token)
        previous = token.kind
    return "".join(word), origin


def traverse(text: str, keep_trace: int = 0, max_steps: int = 10_000_000) -> tuple[Run, list[str], str]:
    """Run the traversal machine on a Newick string.

    Returns the run, the visit order as readable names, and the input word.
    Internal nodes are named after their label if they have one, otherwise
    by the leaves below them.
    """
    tokens = tokenize(text)
    word, origin = skeleton(tokens)
    run = simulate(postorder_machine(), word, max_steps=max_steps, keep_trace=keep_trace)

    # Name each internal node: its label if present, else <leaves below>.
    leaves_below: dict[int, list[str]] = {}
    stack: list[int] = []
    for i, symbol in enumerate(word):
        if symbol == "(":
            stack.append(i)
            leaves_below[i] = []
        elif symbol == ")":
            if stack:
                stack.pop()
        elif symbol == "a":
            for opener in stack:
                leaves_below[opener].append(origin[i].text)
    order: list[str] = []
    for position, symbol in run.visits:
        if symbol == "a":
            order.append(origin[position].text)
        elif symbol == "(":
            order.append("node{" + ",".join(leaves_below.get(position, [])) + "}")
    return run, order, word


# -- the random-access comparison ------------------------------------------


def ram_postorder(text: str) -> tuple[list[str], int]:
    """Post-order traversal on the random-access model, counting unit operations.

    Uses an explicit stack over the parse tree. Each node is pushed once,
    popped once and visited once, so the count is linear in the tree size.
    """
    from src.parser import parse

    root = parse(text)
    operations = 0
    order: list[str] = []
    stack: list[tuple[object, bool]] = [(root, False)]
    operations += 1
    while stack:
        node, expanded = stack.pop()
        operations += 1
        if expanded or node.is_leaf:
            order.append(node.label if node.is_leaf else
                         "node{" + ",".join(node.leaf_labels()) + "}")
            operations += 1
            continue
        stack.append((node, True))
        operations += 1
        for child in node.children:
            stack.append((child, False))
            operations += 1
    return order, operations


def report(text: str, show: int = 40) -> str:
    machine = postorder_machine()
    run, order, word = traverse(text, keep_trace=show)
    n = len(word)
    lines = [
        "Turing machine: post-order traversal of the bracket skeleton",
        "",
        machine.describe(),
        "",
        f"input tree : {text.strip()}",
        f"tape word  : {word}   (n = {n})",
        "",
        f"--- first {min(show, len(run.trace))} instantaneous descriptions (u [state] v)",
    ]
    lines += [f"    {i:>4}: {d}" for i, d in enumerate(run.trace)]
    if run.steps + 1 > len(run.trace):
        lines.append(f"    ... {run.steps + 1 - len(run.trace)} more")
    lines += [
        "",
        f"--- result : {'ACCEPT' if run.accepted else 'REJECT'} in state {run.final_state}"
        f" after {run.steps} steps (bound (n+2)^2 = {(n + 2) ** 2})",
        f"    halted by the machine itself: {'yes' if run.halted else 'NO, step limit reached'}",
        f"    visit order (post-order, children right to left):",
        "      " + " -> ".join(order),
    ]
    if run.accepted:
        _, ops = ram_postorder(text)
        lines.append(f"    RAM traversal of the same tree: {ops} unit operations")
    return "\n".join(lines)


if __name__ == "__main__":
    import sys
    from pathlib import Path

    if len(sys.argv) != 2:
        print("usage: python -m src.turing <newick file>")
        raise SystemExit(2)
    print(report(Path(sys.argv[1]).read_text(encoding="utf-8")))
