"""Grammar simplification: epsilon, unit and useless-symbol elimination.

The three stages run in a fixed order, and the order is forced by the
algorithms rather than chosen for convenience:

  1. Epsilon-elimination first. Rewriting a production to cover the cases
     where a nullable symbol is absent can leave a right-hand side holding a
     single variable, so this stage creates unit productions and must run
     before they are removed.

  2. Unit-production elimination second, for the reason above.

  3. Useless-symbol elimination last, itself in two passes: non-generating
     symbols, then unreachable ones. A symbol can become unreachable only
     once a non-generating symbol has been deleted, so the reverse order
     leaves a grammar that is not fully reduced.

Each stage returns a new Grammar; none mutates its input. Procedures follow
Hopcroft, Motwani and Ullman (2007) and Chavan and Jadhav (2023).
"""

from __future__ import annotations

from itertools import product

from src.grammar import EPSILON, Grammar, is_variable


def _rebuild(
    productions: dict[str, list[tuple[str, ...]]], start: str
) -> Grammar:
    """Recompute V and T from the productions and return a Grammar."""
    variables = set(productions)
    terminals: set[str] = set()
    for rhss in productions.values():
        for rhs in rhss:
            for symbol in rhs:
                if not is_variable(symbol):
                    terminals.add(symbol)
    return Grammar(variables, terminals, productions, start)


def _dedupe(rhss: list[tuple[str, ...]]) -> list[tuple[str, ...]]:
    """Remove duplicate right-hand sides, preserving order."""
    seen: set[tuple[str, ...]] = set()
    out: list[tuple[str, ...]] = []
    for rhs in rhss:
        if rhs not in seen:
            seen.add(rhs)
            out.append(rhs)
    return out


# -- stage 1: epsilon-productions ---------------------------------------


def nullable_variables(grammar: Grammar) -> set[str]:
    """The variables that derive the empty string, as a least fixed point.

    A variable is nullable if it has an empty production, or a production all
    of whose right-hand symbols are themselves nullable. The computation
    starts from the variables with an explicit empty production and repeats
    until no further variable is added.
    """
    nullable: set[str] = set()
    changed = True
    while changed:
        changed = False
        for variable, rhss in grammar.productions.items():
            if variable in nullable:
                continue
            for rhs in rhss:
                if all(symbol in nullable for symbol in rhs):
                    nullable.add(variable)
                    changed = True
                    break
    return nullable


def _expansions(
    rhs: tuple[str, ...], nullable: set[str]
) -> list[tuple[str, ...]]:
    """Every way of keeping or dropping each nullable symbol of `rhs`."""
    choices = [
        (symbol, None) if symbol in nullable else (symbol,) for symbol in rhs
    ]
    results = []
    for combination in product(*choices):
        results.append(tuple(s for s in combination if s is not None))
    return results


def eliminate_epsilon(grammar: Grammar) -> Grammar:
    """Remove epsilon-productions, preserving the language.

    If the start variable is nullable, a new start variable is introduced
    deriving the old one and the empty string, so that the empty string stays
    in the language without an empty production appearing anywhere else.
    """
    nullable = nullable_variables(grammar)
    productions: dict[str, list[tuple[str, ...]]] = {}

    for variable, rhss in grammar.productions.items():
        rewritten: list[tuple[str, ...]] = []
        for rhs in rhss:
            if rhs == EPSILON:
                continue  # the empty production itself goes
            for expansion in _expansions(rhs, nullable):
                if expansion:  # a right-hand side emptied by the rewrite is dropped
                    rewritten.append(expansion)
        productions[variable] = _dedupe(rewritten)

    start = grammar.start
    if start in nullable:
        new_start = _fresh_name(f"{start}0", set(productions))
        productions[new_start] = [(start,), EPSILON]
        start = new_start

    return _rebuild(productions, start)


# -- stage 2: unit productions ------------------------------------------


def unit_pairs(grammar: Grammar) -> dict[str, set[str]]:
    """For each variable, the variables reachable from it by unit productions.

    The reflexive-transitive closure is computed rather than removing chains
    one at a time, because that is what makes the stage correct when the unit
    productions contain a cycle such as A -> B, B -> A.
    """
    pairs: dict[str, set[str]] = {v: {v} for v in grammar.productions}
    changed = True
    while changed:
        changed = False
        for variable in grammar.productions:
            for reachable in list(pairs[variable]):
                for rhs in grammar.alternatives(reachable):
                    if len(rhs) == 1 and is_variable(rhs[0]):
                        target = rhs[0]
                        if target in pairs and target not in pairs[variable]:
                            pairs[variable].add(target)
                            changed = True
    return pairs


def eliminate_unit(grammar: Grammar) -> Grammar:
    """Remove productions whose right-hand side is a single variable."""
    pairs = unit_pairs(grammar)
    productions: dict[str, list[tuple[str, ...]]] = {}

    for variable in grammar.productions:
        collected: list[tuple[str, ...]] = []
        for reachable in pairs[variable]:
            for rhs in grammar.alternatives(reachable):
                if len(rhs) == 1 and is_variable(rhs[0]):
                    continue  # the unit production itself is not carried over
                collected.append(rhs)
        productions[variable] = _dedupe(collected)

    return _rebuild(productions, grammar.start)


# -- stage 3: useless symbols -------------------------------------------


def generating_variables(grammar: Grammar) -> set[str]:
    """Variables that derive at least one string of terminals."""
    generating: set[str] = set()
    changed = True
    while changed:
        changed = False
        for variable, rhss in grammar.productions.items():
            if variable in generating:
                continue
            for rhs in rhss:
                if all(
                    (not is_variable(symbol)) or symbol in generating
                    for symbol in rhs
                ):
                    generating.add(variable)
                    changed = True
                    break
    return generating


def reachable_symbols(grammar: Grammar) -> set[str]:
    """Variables reachable from the start symbol."""
    reachable = {grammar.start}
    frontier = [grammar.start]
    while frontier:
        variable = frontier.pop()
        for rhs in grammar.alternatives(variable):
            for symbol in rhs:
                if is_variable(symbol) and symbol not in reachable:
                    reachable.add(symbol)
                    frontier.append(symbol)
    return reachable


def _restrict(grammar: Grammar, keep: set[str]) -> Grammar:
    """Keep only the variables in `keep`, dropping any production mentioning others."""
    productions: dict[str, list[tuple[str, ...]]] = {}
    for variable, rhss in grammar.productions.items():
        if variable not in keep:
            continue
        kept = [
            rhs
            for rhs in rhss
            if all((not is_variable(s)) or s in keep for s in rhs)
        ]
        productions[variable] = kept
    productions.setdefault(grammar.start, [])
    return _rebuild(productions, grammar.start)


def eliminate_non_generating(grammar: Grammar) -> Grammar:
    """First pass: remove variables that derive no terminal string."""
    return _restrict(grammar, generating_variables(grammar))


def eliminate_unreachable(grammar: Grammar) -> Grammar:
    """Second pass: remove variables not reachable from the start symbol."""
    return _restrict(grammar, reachable_symbols(grammar))


def eliminate_useless(grammar: Grammar) -> Grammar:
    """Both passes, non-generating first. The order matters; see the module docstring."""
    return eliminate_unreachable(eliminate_non_generating(grammar))


# -- the three stages together ------------------------------------------


def _fresh_name(preferred: str, taken: set[str]) -> str:
    """A variable name not already in use."""
    if preferred not in taken:
        return preferred
    index = 1
    while f"{preferred}{index}" in taken:
        index += 1
    return f"{preferred}{index}"


def simplify(grammar: Grammar) -> tuple[Grammar, list[tuple[str, Grammar]]]:
    """Run all three stages in order.

    Returns the simplified grammar and the sequence of intermediate results,
    so that the grammar and its size can be reported after each stage rather
    than only at the end.
    """
    stages: list[tuple[str, Grammar]] = [("original", grammar)]

    after_epsilon = eliminate_epsilon(grammar)
    stages.append(("after epsilon-elimination", after_epsilon))

    after_unit = eliminate_unit(after_epsilon)
    stages.append(("after unit-elimination", after_unit))

    after_useless = eliminate_useless(after_unit)
    stages.append(("after useless-symbol elimination", after_useless))

    return after_useless, stages


def report(grammar: Grammar) -> str:
    """Simplification with the grammar and its size printed after each stage."""
    _, stages = simplify(grammar)
    lines: list[str] = []
    previous: dict[str, int] | None = None
    for name, stage in stages:
        size = stage.size()
        delta = ""
        if previous is not None:
            change = size["productions"] - previous["productions"]
            delta = f"  ({change:+d} productions)"
        lines.append(f"--- {name}{delta}")
        lines.append(
            f"    variables {size['variables']}, "
            f"terminals {size['terminals']}, "
            f"productions {size['productions']}"
        )
        lines.append("\n".join("    " + l for l in str(stage).split("\n")))
        previous = size
    return "\n".join(lines)


if __name__ == "__main__":
    import sys

    from src.grammar import load_grammar

    if len(sys.argv) != 2:
        print("usage: python -m src.simplify <grammar file>")
        raise SystemExit(2)

    print(report(load_grammar(sys.argv[1])))
