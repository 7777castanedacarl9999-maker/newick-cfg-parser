"""CYK recognition, and the language-preservation check built on it.

The Cocke-Younger-Kasami algorithm decides whether a grammar in Chomsky
Normal Form derives a given string, by dynamic programming over substrings.
The table entry for the substring starting at i of length l holds every
variable deriving that substring; the string is in the language when the
start variable appears in the entry covering the whole input.

Its purpose here is not parsing - the recursive-descent parser does that -
but comparison. The original grammar, its simplified form, its Chomsky
Normal Form and its Greibach Normal Form must all accept the same language.
CYK gives one decision procedure that can be applied to each of them, so the
four are compared by the same mechanism rather than by four different ones.

Section 3.10.4 of the paper states the limitation this check carries: a
finite set of tested strings is evidence of equivalence, not proof of it.
"""

from __future__ import annotations

from itertools import product as cartesian

from src.cnf import is_chomsky_normal_form, to_chomsky_normal_form
from src.grammar import EPSILON, Grammar, is_variable


class CYKIndex:
    """A grammar in Chomsky Normal Form, indexed for repeated recognition.

    The table is filled by asking, for each way of splitting a substring,
    which variables have a production A -> B C with B deriving the left part
    and C the right. Scanning every production at every split makes that cost
    proportional to the size of the grammar; indexing the productions by the
    pair on their right-hand side turns it into a lookup. The preservation
    check runs millions of strings through the same grammar, so the index is
    built once and reused.
    """

    def __init__(self, grammar: Grammar) -> None:
        if not is_chomsky_normal_form(grammar):
            raise ValueError("CYK requires a grammar in Chomsky Normal Form")

        self.start = grammar.start
        self.derives_empty = EPSILON in grammar.alternatives(grammar.start)

        # terminal -> variables with A -> a
        self.by_terminal: dict[str, frozenset[str]] = {}
        # (B, C) -> variables with A -> B C
        pairs: dict[tuple[str, str], set[str]] = {}

        singles: dict[str, set[str]] = {}
        for variable, rhss in grammar.productions.items():
            for rhs in rhss:
                if len(rhs) == 1 and not is_variable(rhs[0]):
                    singles.setdefault(rhs[0], set()).add(variable)
                elif len(rhs) == 2:
                    pairs.setdefault((rhs[0], rhs[1]), set()).add(variable)

        self.by_terminal = {t: frozenset(vs) for t, vs in singles.items()}
        self.by_pair: dict[tuple[str, str], frozenset[str]] = {
            k: frozenset(vs) for k, vs in pairs.items()
        }

    def accepts(self, tokens: list[str]) -> bool:
        if not tokens:
            return self.derives_empty

        n = len(tokens)

        # table[length][start] = variables deriving tokens[start : start+length]
        table: list[list[frozenset[str]]] = [
            [frozenset() for _ in range(n)] for _ in range(n + 1)
        ]

        empty = frozenset()
        for i, token in enumerate(tokens):
            table[1][i] = self.by_terminal.get(token, empty)
            if not table[1][i]:
                return False  # a terminal no production derives

        by_pair = self.by_pair
        for length in range(2, n + 1):
            row = table[length]
            for start in range(n - length + 1):
                found: set[str] = set()
                for split in range(1, length):
                    left = table[split][start]
                    right = table[length - split][start + split]
                    if not left or not right:
                        continue
                    for b in left:
                        for c in right:
                            variables = by_pair.get((b, c))
                            if variables:
                                found |= variables
                row[start] = frozenset(found)

        return self.start in table[n][0]


def cyk_accepts(grammar: Grammar, tokens: list[str]) -> bool:
    """True when `grammar`, which must be in Chomsky Normal Form, derives `tokens`."""
    return CYKIndex(grammar).accepts(tokens)


def recognises(grammar: Grammar, tokens: list[str]) -> bool:
    """Decide membership for a grammar in any form, by converting to CNF first."""
    return cyk_accepts(to_chomsky_normal_form(grammar), tokens)


def enumerate_strings(terminals: list[str], max_length: int):
    """Every string of terminals up to `max_length`, shortest first."""
    for length in range(max_length + 1):
        for combination in cartesian(terminals, repeat=length):
            yield list(combination)


def check_language_preservation(
    grammars: dict[str, Grammar],
    terminals: list[str],
    max_length: int,
) -> dict:
    """Confirm every named grammar accepts the same strings up to a length.

    Returns the number of strings tested, the number accepted, and any
    disagreements, each recorded with the string and what each grammar said.

    A finite set of strings is evidence of equivalence, not proof of it.
    """
    prepared = {
        name: CYKIndex(to_chomsky_normal_form(g)) for name, g in grammars.items()
    }

    tested = 0
    accepted = 0
    disagreements: list[dict] = []

    for tokens in enumerate_strings(terminals, max_length):
        tested += 1
        verdicts = {
            name: index.accepts(tokens) for name, index in prepared.items()
        }
        values = set(verdicts.values())
        if len(values) > 1:
            disagreements.append(
                {"string": " ".join(tokens) or "eps", "verdicts": verdicts}
            )
        elif True in values:
            accepted += 1

    return {
        "tested": tested,
        "accepted": accepted,
        "disagreements": disagreements,
        "max_length": max_length,
        "terminals": terminals,
    }


def report(result: dict) -> str:
    """The outcome of a preservation check, with its limitation stated."""
    lines = [
        f"strings tested : {result['tested']:,} "
        f"(every string over {len(result['terminals'])} token classes "
        f"up to length {result['max_length']})",
        f"accepted by all: {result['accepted']:,}",
        f"disagreements  : {len(result['disagreements'])}",
    ]
    for d in result["disagreements"][:10]:
        verdicts = ", ".join(f"{k}={v}" for k, v in d["verdicts"].items())
        lines.append(f"    {d['string']}: {verdicts}")
    if len(result["disagreements"]) > 10:
        lines.append(f"    ... and {len(result['disagreements']) - 10} more")

    lines.append("")
    lines.append(
        "A finite set of tested strings is evidence of equivalence, not proof"
    )
    lines.append(
        "of it. The check can reveal a transformation that changes the"
    )
    lines.append(
        "language; it cannot establish that no transformation does so."
    )
    return "\n".join(lines)


if __name__ == "__main__":
    import sys
    import time

    from src.grammar import load_grammar
    from src.gnf import GreibachLimitExceeded, to_greibach_normal_form
    from src.simplify import simplify

    path = sys.argv[1] if len(sys.argv) > 1 else "data/grammars/newick.txt"
    length = int(sys.argv[2]) if len(sys.argv) > 2 else 4

    original = load_grammar(path)
    simplified, _ = simplify(original)

    grammars = {
        "original": original,
        "simplified": simplified,
        "cnf": to_chomsky_normal_form(original),
    }
    try:
        grammars["gnf"] = to_greibach_normal_form(original)
    except GreibachLimitExceeded as exc:
        print(f"note: Greibach form omitted, {exc}")

    terminals = sorted(original.terminals)
    started = time.time()
    result = check_language_preservation(grammars, terminals, length)
    print(report(result))
    print(f"\nelapsed: {time.time() - started:.1f} s")
