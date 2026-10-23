"""Deterministic finite automata: minimisation and distinguishability.

A DFA is the five-tuple M = (Q, Sigma, delta, q0, F). Minimisation merges
states that no input can tell apart, producing the unique smallest DFA for
the language (up to renaming).

Two algorithms are implemented, because they answer different questions:

  * Partition refinement (Hopcroft, 1971) starts with accepting and
    non-accepting states separated, and repeatedly splits any block whose
    members move to different blocks on some symbol. It terminates when no
    block splits, and the resulting blocks are the states of the minimal DFA.

  * Table filling marks pairs of states as distinguishable, starting with
    pairs where exactly one is accepting, and propagating: if (p, q) move on
    some symbol to a pair already marked, then (p, q) is marked too. The
    shortest string witnessing each distinction is recorded as it is found,
    which is what makes the table useful for explaining a minimisation
    rather than only performing one.

Both are run and their results compared: they must agree, and a disagreement
would indicate an error in one of them.

The automata minimised here are the token automata of the lexical analyser,
which is where a DFA appears in this project.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class DFA:
    """A deterministic finite automaton, M = (Q, Sigma, delta, q0, F)."""

    states: set[str]
    alphabet: set[str]
    transitions: dict[tuple[str, str], str]
    start: str
    accepting: set[str]

    def move(self, state: str, symbol: str) -> str | None:
        return self.transitions.get((state, symbol))

    def accepts(self, text: str) -> bool:
        state = self.start
        for symbol in text:
            state = self.move(state, symbol)
            if state is None:
                return False
        return state in self.accepting

    def reachable(self) -> set[str]:
        """States reachable from the start state."""
        seen = {self.start}
        frontier = [self.start]
        while frontier:
            state = frontier.pop()
            for symbol in self.alphabet:
                target = self.move(state, symbol)
                if target is not None and target not in seen:
                    seen.add(target)
                    frontier.append(target)
        return seen

    def describe(self) -> str:
        lines = [
            "M = (Q, Sigma, delta, q0, F)",
            f"  Q     = {{ {', '.join(sorted(self.states))} }}",
            f"  Sigma = {{ {', '.join(sorted(self.alphabet))} }}",
            f"  q0    = {self.start}",
            f"  F     = {{ {', '.join(sorted(self.accepting)) or '-'} }}",
            "  delta:",
        ]
        for state in sorted(self.states):
            for symbol in sorted(self.alphabet):
                target = self.move(state, symbol)
                if target is not None:
                    lines.append(f"    ({state}, {symbol}) -> {target}")
        return "\n".join(lines)

    def transition_table(self) -> str:
        """delta as a table, for the paper."""
        symbols = sorted(self.alphabet)
        width = max([len(s) for s in self.states] + [6]) + 2
        header = "".ljust(width + 4) + "".join(s.ljust(width) for s in symbols)
        lines = [header, "-" * len(header)]
        for state in sorted(self.states):
            mark = ("->" if state == self.start else "  ") + (
                "*" if state in self.accepting else " "
            )
            row = mark + state.ljust(width)
            for symbol in symbols:
                row += (self.move(state, symbol) or "-").ljust(width)
            lines.append(row)
        return "\n".join(lines)


# -- partition refinement ------------------------------------------------


def minimise(dfa: DFA) -> tuple[DFA, list[list[set[str]]]]:
    """Minimise by partition refinement.

    Returns the minimal DFA and the sequence of partitions, so the refinement
    can be shown step by step rather than only in its final state.
    """
    live = dfa.reachable()
    accepting = {s for s in live if s in dfa.accepting}
    rejecting = live - accepting

    partition = [block for block in (accepting, rejecting) if block]
    history = [[set(b) for b in partition]]

    while True:
        block_of = {
            state: i for i, block in enumerate(partition) for state in block
        }

        refined: list[set[str]] = []
        for block in partition:
            # Group the block's states by where they go on each symbol.
            groups: dict[tuple, set[str]] = {}
            for state in block:
                signature = tuple(
                    block_of.get(dfa.move(state, symbol))
                    for symbol in sorted(dfa.alphabet)
                )
                groups.setdefault(signature, set()).add(state)
            refined.extend(groups.values())

        if len(refined) == len(partition):
            break
        partition = refined
        history.append([set(b) for b in partition])

    # Name each block after its smallest member, for stable output.
    name = {}
    for block in partition:
        label = min(block)
        for state in block:
            name[state] = label

    transitions: dict[tuple[str, str], str] = {}
    for block in partition:
        representative = min(block)
        for symbol in dfa.alphabet:
            target = dfa.move(representative, symbol)
            if target is not None and target in name:
                transitions[(name[representative], symbol)] = name[target]

    minimal = DFA(
        states={min(b) for b in partition},
        alphabet=set(dfa.alphabet),
        transitions=transitions,
        start=name[dfa.start],
        accepting={min(b) for b in partition if b & dfa.accepting},
    )
    return minimal, history


# -- table filling -------------------------------------------------------


DEAD = "(dead)"


def complete(dfa: DFA) -> DFA:
    """Add an explicit dead state so delta is total.

    Table filling needs every transition defined. Treating a missing
    transition as distinguishing on its own is wrong: reaching a dead state
    is not the same as rejecting immediately, because the other state may
    also be non-accepting yet still reach an accepting state later. Making
    the dead state explicit lets the ordinary rule handle it.
    """
    if all(
        (state, symbol) in dfa.transitions
        for state in dfa.states
        for symbol in dfa.alphabet
    ):
        return dfa

    transitions = dict(dfa.transitions)
    for state in dfa.states | {DEAD}:
        for symbol in dfa.alphabet:
            transitions.setdefault((state, symbol), DEAD)

    return DFA(
        states=dfa.states | {DEAD},
        alphabet=set(dfa.alphabet),
        transitions=transitions,
        start=dfa.start,
        accepting=set(dfa.accepting),
    )


def distinguishable_pairs(dfa: DFA) -> dict[tuple[str, str], str]:
    """Mark distinguishable state pairs, with a shortest witness for each.

    The witness is a shortest string on which the two states disagree, and it
    is what turns "these states differ" into an explanation. Pairs are
    examined in order of the witness length found so far, so the first
    witness recorded for a pair is a shortest one.
    """
    total = complete(dfa)
    live = sorted(total.reachable())
    marked: dict[tuple[str, str], str] = {}

    def key(p: str, q: str) -> tuple[str, str]:
        return (p, q) if p < q else (q, p)

    # Base case: exactly one accepting. The empty string tells them apart.
    frontier: list[tuple[str, str]] = []
    for i, p in enumerate(live):
        for q in live[i + 1 :]:
            if (p in total.accepting) != (q in total.accepting):
                marked[key(p, q)] = ""
                frontier.append(key(p, q))

    # Propagate breadth-first, so a pair is reached by a shortest witness:
    # if (p, q) move on `symbol` into an already-marked pair, mark (p, q)
    # with that symbol followed by the pair's witness.
    while frontier:
        nxt: list[tuple[str, str]] = []
        for i, p in enumerate(live):
            for q in live[i + 1 :]:
                if key(p, q) in marked:
                    continue
                for symbol in sorted(total.alphabet):
                    tp = total.move(p, symbol)
                    tq = total.move(q, symbol)
                    if tp == tq:
                        continue
                    witness = marked.get(key(tp, tq))
                    if witness is not None and key(tp, tq) not in nxt:
                        marked[key(p, q)] = symbol + witness
                        nxt.append(key(p, q))
                        break
        if not nxt:
            break
        frontier = nxt

    # Drop pairs involving the synthetic dead state; they are an artefact of
    # completing the automaton, not a fact about the original.
    return {
        pair: witness
        for pair, witness in marked.items()
        if DEAD not in pair
    }


def equivalent_pairs(dfa: DFA) -> list[tuple[str, str]]:
    """Pairs of states no string distinguishes; these are the ones merged."""
    live = sorted(dfa.reachable())
    marked = distinguishable_pairs(dfa)
    out = []
    for i, p in enumerate(live):
        for q in live[i + 1 :]:
            if (p, q) not in marked and (q, p) not in marked:
                out.append((p, q))
    return out


def report(dfa: DFA) -> str:
    """Minimisation with the refinement steps and the distinguishability table."""
    minimal, history = minimise(dfa)
    marked = distinguishable_pairs(dfa)
    equivalent = equivalent_pairs(dfa)

    lines = [
        "--- original automaton",
        "\n".join("    " + l for l in dfa.transition_table().split("\n")),
        f"    reachable states: {len(dfa.reachable())} of {len(dfa.states)}",
        "",
        "--- partition refinement",
    ]
    for i, partition in enumerate(history):
        blocks = "  ".join(
            "{" + ", ".join(sorted(b)) + "}" for b in sorted(partition, key=min)
        )
        lines.append(f"    step {i}: {blocks}")

    lines += ["", "--- distinguishability (shortest witness)"]
    for (p, q), witness in sorted(marked.items()):
        shown = witness if witness else "eps"
        lines.append(f"    {p} vs {q}: distinguishable by {shown!r}")

    if equivalent:
        lines.append("")
        lines.append("--- equivalent states (merged)")
        for p, q in equivalent:
            lines.append(f"    {p} == {q}: no string distinguishes them")
    else:
        lines.append("")
        lines.append("--- no two states are equivalent; the automaton is already minimal")

    lines += [
        "",
        "--- minimal automaton",
        "\n".join("    " + l for l in minimal.transition_table().split("\n")),
        f"    states: {len(dfa.reachable())} -> {len(minimal.states)}",
    ]
    return "\n".join(lines)


# -- the token automata of the lexer -------------------------------------


def number_dfa() -> DFA:
    """Recognises an unsigned decimal: digits, optionally '.' then digits.

    Deliberately built with a redundant state, so that minimisation has
    something to merge and the refinement can be demonstrated.
    """
    digits = set("0123456789")
    alphabet = digits | {"."}
    transitions: dict[tuple[str, str], str] = {}

    for d in digits:
        transitions[("start", d)] = "int"
        transitions[("int", d)] = "int"
        transitions[("point", d)] = "frac"
        transitions[("frac", d)] = "frac2"   # redundant: frac2 behaves as frac
        transitions[("frac2", d)] = "frac"
    transitions[("int", ".")] = "point"

    return DFA(
        states={"start", "int", "point", "frac", "frac2"},
        alphabet=alphabet,
        transitions=transitions,
        start="start",
        accepting={"int", "frac", "frac2"},
    )


def name_dfa() -> DFA:
    """Recognises a name: one or more letters, digits, underscore or hyphen."""
    alphabet = set("abAB01_-")
    transitions: dict[tuple[str, str], str] = {}
    for c in alphabet:
        transitions[("start", c)] = "in"
        transitions[("in", c)] = "in"
    return DFA(
        states={"start", "in"},
        alphabet=alphabet,
        transitions=transitions,
        start="start",
        accepting={"in"},
    )


if __name__ == "__main__":
    import sys

    which = sys.argv[1] if len(sys.argv) > 1 else "number"
    dfa = number_dfa() if which == "number" else name_dfa()
    print(f"Token automaton: {which}")
    print()
    print(report(dfa))
