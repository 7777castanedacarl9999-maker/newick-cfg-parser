"""Conversion to Chomsky Normal Form, with an independent form verifier.

A grammar is in Chomsky Normal Form when every production is either

    A -> B C     exactly two variables
    A -> a       exactly one terminal

with the single exception of S -> eps when the empty string is in the
language, where S is the start variable and appears on no right-hand side.

The conversion assumes a simplified grammar: the form admits neither
epsilon-productions nor unit productions, so src.simplify must run first.
Conversion proceeds in two steps, following Chomsky (1959) as presented by
Hopcroft, Motwani and Ullman (2007):

  1. Every terminal occurring in a right-hand side of length two or more is
     replaced by a new variable introduced for that terminal.
  2. Every right-hand side longer than two symbols is broken into a chain of
     two-symbol productions, so a right-hand side of length k becomes k-1
     productions.

`is_chomsky_normal_form` examines the finished grammar and is written
independently of the conversion, so that an error in the conversion is
detected rather than assumed absent.
"""

from __future__ import annotations

from src.grammar import EPSILON, Grammar, is_variable
from src.simplify import _rebuild, _dedupe, _fresh_name, simplify


def is_chomsky_normal_form(grammar: Grammar) -> bool:
    """True when every production satisfies the defining conditions."""
    start_appears_on_right = any(
        grammar.start in rhs
        for rhss in grammar.productions.values()
        for rhs in rhss
    )

    for variable, rhss in grammar.productions.items():
        for rhs in rhss:
            if rhs == EPSILON:
                # Permitted only for the start variable, and only when the
                # start variable is never produced by another production.
                if variable == grammar.start and not start_appears_on_right:
                    continue
                return False
            if len(rhs) == 1:
                if is_variable(rhs[0]):
                    return False      # a unit production
                continue              # A -> a
            if len(rhs) == 2:
                if all(is_variable(s) for s in rhs):
                    continue          # A -> B C
                return False          # a terminal in a two-symbol right side
            return False              # longer than two symbols
    return True


def describe_violations(grammar: Grammar) -> list[str]:
    """Why a grammar is not in Chomsky Normal Form, one line per production."""
    problems: list[str] = []
    start_appears_on_right = any(
        grammar.start in rhs
        for rhss in grammar.productions.values()
        for rhs in rhss
    )
    for variable, rhss in grammar.productions.items():
        for rhs in rhss:
            text = f"{variable} -> {grammar.format_rhs(rhs)}"
            if rhs == EPSILON:
                if variable != grammar.start:
                    problems.append(f"{text}: epsilon on a non-start variable")
                elif start_appears_on_right:
                    problems.append(
                        f"{text}: start variable is nullable but also appears "
                        f"on a right-hand side"
                    )
            elif len(rhs) == 1 and is_variable(rhs[0]):
                problems.append(f"{text}: unit production")
            elif len(rhs) == 2 and not all(is_variable(s) for s in rhs):
                problems.append(f"{text}: terminal in a two-symbol right side")
            elif len(rhs) > 2:
                problems.append(f"{text}: right side has {len(rhs)} symbols")
    return problems


def to_chomsky_normal_form(grammar: Grammar) -> Grammar:
    """Convert to Chomsky Normal Form, simplifying first."""
    simplified, _ = simplify(grammar)
    productions = {v: list(rhss) for v, rhss in simplified.productions.items()}
    used = set(productions)

    # Step 1: isolate terminals that share a right-hand side with anything else.
    terminal_variable: dict[str, str] = {}

    def variable_for(terminal: str) -> str:
        if terminal not in terminal_variable:
            name = _fresh_name(f"T_{terminal}", used)
            used.add(name)
            terminal_variable[terminal] = name
            productions[name] = [(terminal,)]
        return terminal_variable[terminal]

    for variable in list(productions):
        rewritten: list[tuple[str, ...]] = []
        for rhs in productions[variable]:
            if len(rhs) >= 2:
                rhs = tuple(
                    s if is_variable(s) else variable_for(s) for s in rhs
                )
            rewritten.append(rhs)
        productions[variable] = rewritten

    # Step 2: break right-hand sides longer than two symbols into a chain.
    for variable in list(productions):
        rewritten = []
        for rhs in productions[variable]:
            if len(rhs) <= 2:
                rewritten.append(rhs)
                continue
            # A -> X1 X2 ... Xk becomes
            # A -> X1 C1, C1 -> X2 C2, ..., C(k-2) -> X(k-1) Xk
            current = variable
            symbols = list(rhs)
            first = True
            while len(symbols) > 2:
                helper = _fresh_name(f"{variable}_c", used)
                used.add(helper)
                pair = (symbols[0], helper)
                if first:
                    rewritten.append(pair)
                    first = False
                else:
                    productions.setdefault(current, []).append(pair)
                current = helper
                productions.setdefault(helper, [])
                symbols = symbols[1:]
            if first:
                rewritten.append(tuple(symbols))
            else:
                productions[current].append(tuple(symbols))
        productions[variable] = rewritten

    for variable in productions:
        productions[variable] = _dedupe(productions[variable])

    return _rebuild(productions, simplified.start)


def report(grammar: Grammar) -> str:
    """Conversion with sizes before and after, and the form check."""
    before = grammar.size()
    converted = to_chomsky_normal_form(grammar)
    after = converted.size()
    valid = is_chomsky_normal_form(converted)

    lines = [
        "--- before conversion",
        f"    variables {before['variables']}, terminals {before['terminals']}, "
        f"productions {before['productions']}",
        "\n".join("    " + l for l in str(grammar).split("\n")),
        "--- in Chomsky Normal Form",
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
        print("usage: python -m src.cnf <grammar file>")
        raise SystemExit(2)

    print(report(load_grammar(sys.argv[1])))
