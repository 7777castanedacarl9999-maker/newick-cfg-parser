"""The Myhill-Nerode theorem applied to the token automata.

Two strings x and y are indistinguishable with respect to a language L when
no extension tells them apart:

    for every z,  xz in L  if and only if  yz in L

This is an equivalence relation on strings, written here as x ~ y. The
Myhill-Nerode theorem states that L is regular exactly when ~ has finitely
many equivalence classes, and that the minimal DFA for L has one state per
class.

The connection to minimisation is direct: the states merged by partition
refinement are exactly the states reached by strings in the same class. This
module makes that correspondence explicit, by grouping strings according to
the state they reach and confirming that strings reaching the same state are
indistinguishable while strings reaching different states are not.

It also records the other direction of the theorem: the argument in
src.pumping shows the Newick language has infinitely many classes, which is
the Myhill-Nerode form of the statement that it is not regular.

Definitions follow Hopcroft, Motwani and Ullman (2007) and Sipser (2013).
"""

from __future__ import annotations

from itertools import product

from src.dfa_min import DFA, distinguishable_pairs, minimise, name_dfa, number_dfa


def state_reached(dfa: DFA, text: str) -> str | None:
    """The state `text` leads to, or None when it leaves the automaton."""
    state = dfa.start
    for symbol in text:
        state = dfa.move(state, symbol)
        if state is None:
            return None
    return state


def strings_up_to(alphabet: list[str], length: int):
    """Every string over `alphabet` up to `length`, shortest first."""
    for n in range(length + 1):
        for combination in product(alphabet, repeat=n):
            yield "".join(combination)


def equivalence_classes(
    dfa: DFA, sample_alphabet: list[str] | None = None, length: int = 3
) -> dict[str, list[str]]:
    """Group sample strings by the state they reach.

    Each group is a subset of one Myhill-Nerode class: strings reaching the
    same state of a minimal DFA are indistinguishable, by construction.
    """
    alphabet = sorted(sample_alphabet or dfa.alphabet)
    classes: dict[str, list[str]] = {}
    for text in strings_up_to(alphabet, length):
        state = state_reached(dfa, text)
        label = state if state is not None else "(outside)"
        classes.setdefault(label, []).append(text)
    return classes


def verify_correspondence(
    dfa: DFA, sample_alphabet: list[str] | None = None, length: int = 3
) -> dict:
    """Check the theorem's claim on sample strings.

    For every pair of sample strings, compare whether they reach the same
    state of the minimal DFA with whether any sample extension distinguishes
    them. The two must agree.
    """
    minimal, _ = minimise(dfa)
    alphabet = sorted(sample_alphabet or dfa.alphabet)
    samples = list(strings_up_to(alphabet, length))
    extensions = list(strings_up_to(alphabet, length))

    agreements = 0
    disagreements: list[tuple[str, str, str]] = []

    for i, x in enumerate(samples):
        for y in samples[i + 1 :]:
            same_state = state_reached(minimal, x) == state_reached(minimal, y)

            witness = None
            for z in extensions:
                if minimal.accepts(x + z) != minimal.accepts(y + z):
                    witness = z
                    break

            indistinguishable = witness is None
            if same_state == indistinguishable:
                agreements += 1
            else:
                disagreements.append((x, y, witness or ""))

    reached = set(state_reached(minimal, s) for s in samples)
    dead_class = None in reached

    return {
        "samples": len(samples),
        "pairs": agreements + len(disagreements),
        "agreements": agreements,
        "disagreements": disagreements,
        "live_classes": len(reached - {None}),
        "dead_class": dead_class,
        "classes": len(reached),
        "minimal_states": len(minimal.states),
    }


def report(dfa: DFA, sample_alphabet: list[str] | None = None, length: int = 3) -> str:
    """The equivalence classes, and the check that they match the minimal DFA."""
    minimal, _ = minimise(dfa)
    classes = equivalence_classes(minimal, sample_alphabet, length)
    outcome = verify_correspondence(dfa, sample_alphabet, length)

    lines = [
        f"Sample strings up to length {length} over "
        f"{{{', '.join(sorted(sample_alphabet or dfa.alphabet))}}}",
        "",
        "--- equivalence classes, by the state each string reaches",
    ]
    for state in sorted(classes):
        members = classes[state]
        shown = ", ".join(repr(m) if m else "eps" for m in members[:8])
        more = f", ... ({len(members)} strings)" if len(members) > 8 else ""
        accepting = (
            " [accepting]" if state in minimal.accepting else ""
        )
        lines.append(f"    {state}{accepting}: {shown}{more}")

    lines += [
        "",
        "--- correspondence with the minimal automaton",
        f"    live classes     : {outcome['live_classes']}",
        f"    minimal states   : {outcome['minimal_states']}",
        f"    pairs checked    : {outcome['pairs']}",
        f"    agreements       : {outcome['agreements']}",
        f"    disagreements    : {len(outcome['disagreements'])}",
    ]
    if outcome["dead_class"]:
        lines.append(
            "    plus one further class, the strings that leave the automaton"
        )
        lines.append(
            "    and can never be completed; the minimal automaton omits that"
        )
        lines.append(
            "    dead state, so it has one state fewer than there are classes."
        )
    for x, y, z in outcome["disagreements"][:5]:
        lines.append(f"      {x!r} vs {y!r}: distinguished by {z!r}")

    if not outcome["disagreements"]:
        lines += [
            "",
            "    Every pair of sample strings reaching the same state is",
            "    indistinguishable by any sample extension, and every pair",
            "    reaching different states is distinguished by one. The states",
            "    of the minimal automaton are the Myhill-Nerode classes.",
        ]

    lines += [
        "",
        "--- the Newick language itself",
        "    The pumping-lemma argument in src.pumping shows that for every p",
        "    the strings ( ^1 .. ( ^p are pairwise distinguishable: ( ^i and",
        "    ( ^j with i < j are told apart by name ) ^i ;, which completes the",
        "    first and not the second. So the relation has infinitely many",
        "    classes, and by Myhill-Nerode the language is not regular. This is",
        "    the same fact the pumping lemma establishes, stated in terms of",
        "    equivalence classes rather than decompositions.",
    ]
    return "\n".join(lines)


def newick_prefix_classes(up_to: int = 5) -> list[tuple[str, str]]:
    """Pairwise-distinguishable prefixes of the Newick language.

    Returns (prefix, distinguishing suffix) for ( ^1 .. ( ^up_to, showing
    directly that the number of equivalence classes is unbounded.
    """
    from src.parser import is_valid

    rows = []
    for i in range(1, up_to + 1):
        prefix = "(" * i
        suffix = "A" + ")" * i + ";"
        assert is_valid(prefix + suffix), prefix + suffix
        rows.append((prefix, suffix))
    return rows


if __name__ == "__main__":
    import sys

    which = sys.argv[1] if len(sys.argv) > 1 else "number"
    dfa = number_dfa() if which == "number" else name_dfa()
    sample = ["0", "1", "."] if which == "number" else ["a", "0", "_"]

    print(f"Token automaton: {which}")
    print()
    print(report(dfa, sample, 3))
    print()
    print("Distinguishable prefixes of the Newick language:")
    for prefix, suffix in newick_prefix_classes():
        print(f"    {prefix!r:<10} completed by {suffix!r}")
