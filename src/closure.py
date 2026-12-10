"""Closure properties of context-free languages, demonstrated by construction.

For grammars G1 = (V1, T1, P1, S1) and G2 = (V2, T2, P2, S2) with disjoint
variable sets (variables of G2 are renamed with a suffix when they clash),
a new start variable S gives (Hopcroft et al., 2007, sec. 7.3):

    union          S -> S1 | S2
    concatenation  S -> S1 S2
    Kleene star    S -> S1 S | eps

Each result is again a context-free grammar, which is the proof that the
context-free languages are closed under these operations. The demonstration
checks the constructions with the CYK recogniser on every token string up
to a length, comparing against the definition (w in L1 or w in L2; some
split of w into a part of L1 and a part of L2; w a concatenation of zero or
more strings of L1).

Intersection is the classic non-closure: {a^n b^n c^m} and {a^m b^n c^n}
are both context-free, and their intersection {a^n b^n c^n} is not (by the
pumping lemma for context-free languages). The report states this
argument; it is a proof, not something a finite test could show.
"""

from __future__ import annotations

from itertools import product

from src.cyk import recognises
from src.grammar import EPSILON, Grammar, parse_grammar


def _rename(grammar: Grammar, taken: set[str], suffix: str) -> Grammar:
    clash = grammar.variables & taken
    if not clash:
        return grammar.copy()
    mapping = {v: (v + suffix if v in clash else v) for v in grammar.variables}

    def sub(rhs):
        return tuple(mapping.get(s, s) for s in rhs)

    return Grammar(
        {mapping[v] for v in grammar.variables},
        set(grammar.terminals),
        {mapping[v]: [sub(r) for r in rhss] for v, rhss in grammar.productions.items()},
        mapping[grammar.start],
    )


def _fresh(taken: set[str], name: str = "S0") -> str:
    while name in taken:
        name += "'"
    return name


def union(g1: Grammar, g2: Grammar) -> Grammar:
    g2 = _rename(g2, g1.variables, "2")
    start = _fresh(g1.variables | g2.variables)
    productions = {**g1.productions, **g2.productions, start: [(g1.start,), (g2.start,)]}
    return Grammar(g1.variables | g2.variables | {start}, g1.terminals | g2.terminals, productions, start)


def concatenation(g1: Grammar, g2: Grammar) -> Grammar:
    g2 = _rename(g2, g1.variables, "2")
    start = _fresh(g1.variables | g2.variables)
    productions = {**g1.productions, **g2.productions, start: [(g1.start, g2.start)]}
    return Grammar(g1.variables | g2.variables | {start}, g1.terminals | g2.terminals, productions, start)


def star(g1: Grammar) -> Grammar:
    start = _fresh(g1.variables)
    productions = {**g1.productions, start: [(g1.start, start), EPSILON]}
    return Grammar(g1.variables | {start}, set(g1.terminals), productions, start)


DEMO_1 = "S -> a S b | a b"            # {a^n b^n : n >= 1}
DEMO_2 = "S -> c S | c"                # {c^m : m >= 1}


def _member(grammar: Grammar, word: tuple[str, ...]) -> bool:
    return recognises(grammar, list(word))


def verify(max_length: int = 6) -> list[tuple[str, int, int]]:
    """Check each construction against its definition on all strings up to max_length."""
    g1, g2 = parse_grammar(DEMO_1), parse_grammar(DEMO_2)
    built = {"union": union(g1, g2), "concatenation": concatenation(g1, g2), "star": star(g1)}
    alphabet = sorted(g1.terminals | g2.terminals)
    in1 = {}
    in2 = {}

    def m1(w):
        if w not in in1:
            in1[w] = _member(g1, w) if w else False
        return in1[w]

    def m2(w):
        if w not in in2:
            in2[w] = _member(g2, w) if w else False
        return in2[w]

    def in_star(w):
        if not w:
            return True
        return any(m1(w[:i]) and in_star(w[i:]) for i in range(1, len(w) + 1))

    expected = {
        "union": lambda w: m1(w) or m2(w),
        "concatenation": lambda w: any(m1(w[:i]) and m2(w[i:]) for i in range(1, len(w))),
        "star": in_star,
    }
    results = []
    for name, grammar in built.items():
        checked = disagreements = 0
        for length in range(max_length + 1):
            for word in product(alphabet, repeat=length):
                checked += 1
                actual = _member(grammar, word) if word else (EPSILON in grammar.productions[grammar.start])
                if actual != expected[name](word):
                    disagreements += 1
        results.append((name, checked, disagreements))
    return results


def report(max_length: int = 6) -> str:
    g1, g2 = parse_grammar(DEMO_1), parse_grammar(DEMO_2)
    lines = [
        "Closure properties of context-free languages",
        "",
        "L1 = { a^n b^n : n >= 1 }      " + DEMO_1,
        "L2 = { c^m : m >= 1 }          " + DEMO_2,
        "",
        "--- union L1 ∪ L2", str(union(g1, g2)), "",
        "--- concatenation L1 L2", str(concatenation(g1, g2)), "",
        "--- Kleene star L1*", str(star(g1)), "",
        f"--- each construction checked against its definition on every string up to length {max_length}",
    ]
    for name, checked, bad in verify(max_length):
        lines.append(f"    {name:<14} {checked} strings, {bad} disagreements")
    lines += [
        "",
        "--- intersection is NOT closed",
        "    A = { a^n b^n c^m } and B = { a^m b^n c^n } are context-free,",
        "    but A ∩ B = { a^n b^n c^n }, which the pumping lemma for context-free",
        "    languages shows is not context-free. Hence the class is not closed under",
        "    intersection, and (by De Morgan, since it is closed under union) not under",
        "    complement either.",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    print(report())
