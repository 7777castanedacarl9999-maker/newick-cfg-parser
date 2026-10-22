"""Conversion to Greibach Normal Form, with an independent form verifier.

A grammar is in Greibach Normal Form when every production has the shape

    A -> a X1 X2 ... Xn        n >= 0

that is, a single terminal followed by zero or more variables, with the usual
exception of S -> eps when the empty string is in the language.

Conversion starts from Chomsky Normal Form and follows Greibach (1965) as
presented by Hopcroft, Motwani and Ullman (2007):

  1. Order the variables A1 ... An.
  2. For each i in order, and each j < i, replace any production
     Ai -> Aj alpha by the right-hand sides of Aj substituted in place, so
     that no production of Ai begins with an earlier variable.
  3. Remove the immediate left recursion this exposes, by introducing a new
     variable for each left-recursive variable and rewriting the recursion as
     right recursion. Substitution alone cannot remove left recursion, which
     is why this step is separate.
  4. Work backwards through the order, substituting so that every production
     begins with a terminal.

`is_greibach_normal_form` is written independently of the conversion.
"""

from __future__ import annotations

from src.grammar import EPSILON, Grammar, is_variable
from src.cnf import to_chomsky_normal_form
from src.simplify import _dedupe, _fresh_name, _rebuild


def is_greibach_normal_form(grammar: Grammar) -> bool:
    """True when every production is a terminal followed by variables."""
    start_appears_on_right = any(
        grammar.start in rhs
        for rhss in grammar.productions.values()
        for rhs in rhss
    )

    for variable, rhss in grammar.productions.items():
        for rhs in rhss:
            if rhs == EPSILON:
                if variable == grammar.start and not start_appears_on_right:
                    continue
                return False
            if is_variable(rhs[0]):
                return False                       # must start with a terminal
            if any(not is_variable(s) for s in rhs[1:]):
                return False                       # only variables may follow
    return True


def describe_violations(grammar: Grammar) -> list[str]:
    """Why a grammar is not in Greibach Normal Form."""
    problems: list[str] = []
    for variable, rhss in grammar.productions.items():
        for rhs in rhss:
            text = f"{variable} -> {grammar.format_rhs(rhs)}"
            if rhs == EPSILON:
                if variable != grammar.start:
                    problems.append(f"{text}: epsilon on a non-start variable")
            elif is_variable(rhs[0]):
                problems.append(f"{text}: begins with a variable")
            elif any(not is_variable(s) for s in rhs[1:]):
                problems.append(f"{text}: a terminal follows the first symbol")
    return problems


def _remove_immediate_left_recursion(
    variable: str,
    rhss: list[tuple[str, ...]],
    used: set[str],
) -> tuple[list[tuple[str, ...]], str | None, list[tuple[str, ...]]]:
    """Rewrite A -> A alpha | beta as A -> beta | beta A', A' -> alpha | alpha A'."""
    recursive = [rhs[1:] for rhs in rhss if rhs and rhs[0] == variable]
    others = [rhs for rhs in rhss if not (rhs and rhs[0] == variable)]

    if not recursive:
        return rhss, None, []

    helper = _fresh_name(f"{variable}_r", used)
    used.add(helper)

    new_main = [rhs for rhs in others]
    new_main += [rhs + (helper,) for rhs in others]

    helper_rhss = [tuple(alpha) for alpha in recursive]
    helper_rhss += [tuple(alpha) + (helper,) for alpha in recursive]

    return _dedupe(new_main), helper, _dedupe(helper_rhss)


class GreibachLimitExceeded(Exception):
    """The conversion exceeded its production budget.

    Greibach conversion substitutes each variable's right-hand sides into
    every production that begins with it, and does so repeatedly. On a dense
    grammar the intermediate result grows multiplicatively, and the final
    grammar can be exponentially larger than the input. This is a property of
    the algorithm, not a defect in this implementation.

    The budget turns that growth into a reported limitation rather than an
    exhausted machine. Simplification and Chomsky conversion are unaffected
    and handle the same grammars without difficulty.
    """


DEFAULT_PRODUCTION_BUDGET = 20_000


def to_greibach_normal_form(
    grammar: Grammar, budget: int = DEFAULT_PRODUCTION_BUDGET
) -> Grammar:
    """Convert to Greibach Normal Form, via Chomsky Normal Form.

    Raises GreibachLimitExceeded if the intermediate grammar grows past
    `budget` productions.
    """
    cnf = to_chomsky_normal_form(grammar)

    def check(productions: dict[str, list[tuple[str, ...]]], stage: str) -> None:
        total = sum(len(rhss) for rhss in productions.values())
        if total > budget:
            raise GreibachLimitExceeded(
                f"conversion exceeded {budget} productions during {stage} "
                f"(reached {total}); the input had "
                f"{grammar.production_count()} productions and its Chomsky "
                f"Normal Form {cnf.production_count()}"
            )

    # A stable order with the start variable first.
    order = [cnf.start] + sorted(v for v in cnf.productions if v != cnf.start)
    rank = {variable: i for i, variable in enumerate(order)}
    productions = {v: list(cnf.alternatives(v)) for v in order}
    used = set(productions)
    helpers: list[str] = []

    # Steps 2 and 3: no production of Ai may begin with Aj for j < i.
    for i, ai in enumerate(order):
        for j in range(i):
            aj = order[j]
            rewritten: list[tuple[str, ...]] = []
            for rhs in productions[ai]:
                if rhs and rhs[0] == aj:
                    for sub in productions[aj]:
                        rewritten.append(tuple(sub) + rhs[1:])
                else:
                    rewritten.append(rhs)
            productions[ai] = _dedupe(rewritten)
            check(productions, "forward substitution")

        productions[ai], helper, helper_rhss = _remove_immediate_left_recursion(
            ai, productions[ai], used
        )
        if helper is not None:
            productions[helper] = helper_rhss
            helpers.append(helper)
            rank[helper] = len(rank)

    # Step 4: substitute backwards so every production starts with a terminal.
    for ai in reversed(order):
        changed = True
        while changed:
            changed = False
            rewritten = []
            for rhs in productions[ai]:
                if rhs and is_variable(rhs[0]):
                    for sub in productions[rhs[0]]:
                        rewritten.append(tuple(sub) + rhs[1:])
                    changed = True
                else:
                    rewritten.append(rhs)
            productions[ai] = _dedupe(rewritten)
            check(productions, "back substitution")

    # The helper variables introduced for left recursion need the same pass.
    for helper in helpers:
        changed = True
        while changed:
            changed = False
            rewritten = []
            for rhs in productions[helper]:
                if rhs and is_variable(rhs[0]):
                    for sub in productions[rhs[0]]:
                        rewritten.append(tuple(sub) + rhs[1:])
                    changed = True
                else:
                    rewritten.append(rhs)
            productions[helper] = _dedupe(rewritten)
            check(productions, "helper substitution")

    return _rebuild(productions, cnf.start)


def report(grammar: Grammar) -> str:
    """Conversion with sizes before and after, and the form check."""
    before = grammar.size()
    converted = to_greibach_normal_form(grammar)
    after = converted.size()
    valid = is_greibach_normal_form(converted)

    lines = [
        "--- before conversion",
        f"    variables {before['variables']}, terminals {before['terminals']}, "
        f"productions {before['productions']}",
        "--- in Greibach Normal Form",
        f"    variables {after['variables']}, terminals {after['terminals']}, "
        f"productions {after['productions']} "
        f"({after['productions'] - before['productions']:+d})",
        "\n".join("    " + l for l in str(converted).split("\n")),
        f"--- form verified independently: {'yes' if valid else 'NO'}",
    ]
    if not valid:
        lines.extend("    " + p for p in describe_violations(converted))
    return "\n".join(lines)


if __name__ == "__main__":
    import sys

    from src.grammar import load_grammar

    if len(sys.argv) != 2:
        print("usage: python -m src.gnf <grammar file>")
        raise SystemExit(2)

    print(report(load_grammar(sys.argv[1])))
