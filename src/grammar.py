"""Context-free grammar representation: G = (V, T, P, S).

The file format is specified in docs/grammar-file-format.md. In short:

    one production per line        S -> A B
    alternatives separated by |    A -> a | b
    symbols separated by spaces
    uppercase initial = variable, anything else = terminal
    'eps' is the reserved empty-string marker
    the start symbol is the left side of the first line

Two rules in that document are decisions rather than facts, and both are
enforced here:

  * 'eps' is reserved and may not be used as a terminal.
  * A variable used on a right-hand side with no production of its own makes
    the grammar invalid (GRAM-I04). A variable that has productions but is
    non-generating or unreachable is valid (GRAM-S01, GRAM-S02); removing it
    is the job of the useless-symbol stage, which would have nothing to do if
    the loader rejected it here.

A production's right-hand side is a tuple of symbols. The empty tuple is ε.
Productions are stored as a dict from variable to a list of right-hand sides,
because every later stage - simplification, the normal forms, the PDA
construction - looks up a variable's alternatives repeatedly and never needs
the productions in file order.
"""

from __future__ import annotations

from pathlib import Path

EPSILON = ()          # the empty right-hand side
EPSILON_TOKEN = "eps"  # how ε is written in a grammar file

# Characters permitted in a symbol. Anything else is a stray symbol (GRAM-I05).
SYMBOL_CHARS = set(
    "abcdefghijklmnopqrstuvwxyz"
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    "0123456789"
    "_-.,;:()"
)


class GrammarError(Exception):
    """Raised when a grammar file does not define a well-formed grammar."""


def is_variable(symbol: str) -> bool:
    """A symbol is a variable when its first character is an uppercase letter."""
    return bool(symbol) and symbol[0].isupper()


class Grammar:
    """A context-free grammar G = (V, T, P, S)."""

    def __init__(
        self,
        variables: set[str],
        terminals: set[str],
        productions: dict[str, list[tuple[str, ...]]],
        start: str,
    ) -> None:
        self.variables = variables
        self.terminals = terminals
        self.productions = productions
        self.start = start

    # -- queries -------------------------------------------------------

    def alternatives(self, variable: str) -> list[tuple[str, ...]]:
        """The right-hand sides of `variable`, or an empty list if it has none."""
        return self.productions.get(variable, [])

    def production_count(self) -> int:
        """Total number of productions, counting each alternative separately."""
        return sum(len(rhss) for rhss in self.productions.values())

    def size(self) -> dict[str, int]:
        """Counts reported before and after each transformation stage."""
        return {
            "variables": len(self.variables),
            "terminals": len(self.terminals),
            "productions": self.production_count(),
        }

    def copy(self) -> "Grammar":
        """A deep enough copy that transforming the result leaves this one intact."""
        return Grammar(
            set(self.variables),
            set(self.terminals),
            {v: list(rhss) for v, rhss in self.productions.items()},
            self.start,
        )

    # -- display -------------------------------------------------------

    def format_rhs(self, rhs: tuple[str, ...]) -> str:
        return EPSILON_TOKEN if rhs == EPSILON else " ".join(rhs)

    def __str__(self) -> str:
        """The grammar in the same format it is read from."""
        lines = []
        for variable in self._ordered_variables():
            rhss = self.productions.get(variable, [])
            if not rhss:
                continue
            alts = " | ".join(self.format_rhs(rhs) for rhs in rhss)
            lines.append(f"{variable} -> {alts}")
        return "\n".join(lines)

    def _ordered_variables(self) -> list[str]:
        """Start symbol first, then the rest in sorted order, for stable output."""
        rest = sorted(v for v in self.productions if v != self.start)
        return ([self.start] if self.start in self.productions else []) + rest

    def describe(self) -> str:
        """The four-tuple written out, as section 3.3 of the paper presents it."""
        variables = ", ".join(self._ordered_variables())
        terminals = ", ".join(sorted(self.terminals))
        return (
            f"G = (V, T, P, S)\n"
            f"  V = {{ {variables} }}\n"
            f"  T = {{ {terminals} }}\n"
            f"  S = {self.start}\n"
            f"  P =\n" + "\n".join("    " + line for line in str(self).split("\n"))
        )


def _split_alternatives(rhs_text: str, line_number: int) -> list[tuple[str, ...]]:
    """Split one right-hand side on '|' and tokenise each alternative.

    An alternative with no symbols is an error, not an ε-production. The two
    are only distinguishable here, before `eps` is converted to the empty
    tuple: 'S -> a | eps' has a token in its second alternative, 'S -> a |'
    has none. Filtering out blank alternatives would hide exactly the defect
    GRAM-I03 tests for, so nothing is filtered.
    """
    alternatives: list[tuple[str, ...]] = []

    for alternative in rhs_text.split("|"):
        symbols = alternative.split()

        if not symbols:
            raise GrammarError(
                f"line {line_number}: empty alternative "
                f"(a '|' with no symbols on one side)"
            )

        for symbol in symbols:
            stray = set(symbol) - SYMBOL_CHARS
            if stray:
                raise GrammarError(
                    f"line {line_number}: stray character "
                    f"{''.join(sorted(stray))!r} in symbol {symbol!r}"
                )

        if EPSILON_TOKEN in symbols:
            if len(symbols) > 1:
                raise GrammarError(
                    f"line {line_number}: {EPSILON_TOKEN!r} cannot appear "
                    f"alongside other symbols"
                )
            alternatives.append(EPSILON)
        else:
            alternatives.append(tuple(symbols))

    return alternatives


def parse_grammar(text: str) -> Grammar:
    """Build a Grammar from the contents of a grammar file."""
    productions: dict[str, list[tuple[str, ...]]] = {}
    start: str | None = None

    for line_number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line:
            continue

        if "->" not in line:
            raise GrammarError(
                f"line {line_number}: no '->' in {line!r}"
            )

        lhs_text, rhs_text = line.split("->", 1)
        lhs_symbols = lhs_text.split()

        if len(lhs_symbols) != 1:
            raise GrammarError(
                f"line {line_number}: left-hand side must be a single symbol, "
                f"found {lhs_text.strip()!r}"
            )

        lhs = lhs_symbols[0]
        if not is_variable(lhs):
            raise GrammarError(
                f"line {line_number}: left-hand side {lhs!r} is not a variable "
                f"(a variable starts with an uppercase letter)"
            )

        if start is None:
            start = lhs

        productions.setdefault(lhs, []).extend(
            _split_alternatives(rhs_text, line_number)
        )

    if start is None:
        raise GrammarError("the grammar file contains no productions")

    variables = set(productions)
    terminals: set[str] = set()
    undefined: set[str] = set()

    for rhss in productions.values():
        for rhs in rhss:
            for symbol in rhs:
                if is_variable(symbol):
                    if symbol not in variables:
                        undefined.add(symbol)
                else:
                    terminals.add(symbol)

    if undefined:
        raise GrammarError(
            "variable(s) used but never defined: "
            + ", ".join(sorted(undefined))
        )

    return Grammar(variables, terminals, productions, start)


def load_grammar(path: str | Path) -> Grammar:
    """Read a grammar file and return the Grammar it defines.

    Raises GrammarError if the file does not define a well-formed grammar.
    """
    return parse_grammar(Path(path).read_text(encoding="utf-8"))


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        print("usage: python -m src.grammar <grammar file>")
        raise SystemExit(2)

    try:
        print(load_grammar(sys.argv[1]).describe())
    except GrammarError as exc:
        print(f"invalid grammar: {exc}")
        raise SystemExit(1)
