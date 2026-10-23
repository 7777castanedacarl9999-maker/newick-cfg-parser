"""The Newick language is not regular: a pumping-lemma argument.

The pumping lemma for regular languages (Bar-Hillel, Perles and Shamir, 1961)
states that for every regular language L there is a pumping length p such
that every string s in L with |s| >= p can be written s = xyz with

    |xy| <= p,   |y| >= 1,   and   x y^i z in L for every i >= 0.

To show a language is not regular it suffices to exhibit, for an arbitrary p,
one string in the language that cannot be decomposed this way.

The witness used here is

    s_p = ( ^p  name  ) ^p  ;

a single leaf nested p deep, which is in the Newick language for every p.
Because |xy| <= p and the first p characters of s_p are all opening
parentheses, y consists only of opening parentheses, and |y| >= 1 means at
least one. Pumping to i = 2 therefore adds parentheses on the left without
adding any on the right, so the result has more opening than closing
parentheses and is not in the language.

This module demonstrates the argument on concrete values rather than
asserting it: for a given p it enumerates every decomposition the lemma
permits and shows the parser rejecting the pumped string in each case.
"""

from __future__ import annotations

from src.parser import is_valid


def witness(p: int) -> str:
    """The string ( ^p name ) ^p ; used to contradict the lemma."""
    return "(" * p + "A" + ")" * p + ";"


def decompositions(s: str, p: int):
    """Every (x, y, z) with |xy| <= p and |y| >= 1, as the lemma permits."""
    for split in range(p + 1):
        for length in range(1, p - split + 1):
            x = s[:split]
            y = s[split : split + length]
            z = s[split + length :]
            yield x, y, z


def pump(x: str, y: str, z: str, i: int) -> str:
    """x y^i z."""
    return x + y * i + z


def demonstrate(p: int = 3, pump_to: int = 2) -> dict:
    """Check every permitted decomposition of the witness for pumping length p.

    Returns the witness, whether it is in the language, how many
    decompositions were examined, and how many of them produced a string
    still in the language when pumped. The argument succeeds when that last
    count is zero.
    """
    s = witness(p)
    results = []

    for x, y, z in decompositions(s, p):
        pumped = pump(x, y, z, pump_to)
        results.append(
            {
                "x": x,
                "y": y,
                "z": z,
                "pumped": pumped,
                "in_language": is_valid(pumped),
            }
        )

    survivors = [r for r in results if r["in_language"]]

    return {
        "p": p,
        "i": pump_to,
        "witness": s,
        "witness_in_language": is_valid(s),
        "decompositions": len(results),
        "survivors": len(survivors),
        "results": results,
    }


def report(p: int = 3, pump_to: int = 2, show: int = 12) -> str:
    """The argument written out for one pumping length."""
    outcome = demonstrate(p, pump_to)

    lines = [
        "Claim: the Newick language is not regular.",
        "",
        "Suppose it were. Then the pumping lemma for regular languages gives a",
        "pumping length p such that every string s in the language with",
        "|s| >= p can be written s = x y z with |xy| <= p, |y| >= 1, and",
        "x y^i z in the language for every i >= 0.",
        "",
        f"Take p = {outcome['p']} and the string",
        "",
        f"    s = ( ^{p} name ) ^{p} ;  =  {outcome['witness']}",
        "",
        f"s is in the language: {outcome['witness_in_language']}",
        f"|s| = {len(outcome['witness'])} >= p = {outcome['p']}",
        "",
        f"The lemma permits {outcome['decompositions']} decompositions of s.",
        f"Each is pumped to i = {outcome['i']} and tested:",
        "",
        f"    {'x':<10}{'y':<10}{'x y^' + str(outcome['i']) + ' z':<22}in language",
    ]

    for r in outcome["results"][:show]:
        lines.append(
            f"    {r['x'] or 'eps':<10}{r['y']:<10}{r['pumped']:<22}"
            f"{r['in_language']}"
        )
    if len(outcome["results"]) > show:
        lines.append(f"    ... {len(outcome['results']) - show} more, all False")

    lines += [
        "",
        f"Decompositions still in the language after pumping: "
        f"{outcome['survivors']}",
        "",
    ]

    if outcome["survivors"] == 0:
        lines += [
            "No decomposition survives, so the lemma fails for this string and",
            "the language is not regular.",
            "",
            "The reason is structural rather than particular to p. Since",
            "|xy| <= p and the first p characters of s are all opening",
            "parentheses, y is a non-empty run of opening parentheses. Pumping",
            "adds opening parentheses without adding closing ones, so the",
            "result has unbalanced parentheses and the grammar rejects it. The",
            "argument therefore holds for every p, not only the one tested.",
        ]
    else:
        lines.append(
            "A decomposition survived, which means the witness or the test is "
            "wrong; the argument does not hold as written."
        )

    return "\n".join(lines)


def decomposition_table(up_to: int = 6) -> list[tuple[int, int, int]]:
    """For p = 1 .. up_to: the decompositions examined and how many survived."""
    rows = []
    for p in range(1, up_to + 1):
        outcome = demonstrate(p)
        rows.append((p, outcome["decompositions"], outcome["survivors"]))
    return rows


if __name__ == "__main__":
    import sys

    p = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    print(report(p))
    print()
    print("Across several pumping lengths:")
    print(f"    {'p':>3}{'decompositions':>17}{'survivors':>12}")
    for p, total, survivors in decomposition_table():
        print(f"    {p:>3}{total:>17}{survivors:>12}")
