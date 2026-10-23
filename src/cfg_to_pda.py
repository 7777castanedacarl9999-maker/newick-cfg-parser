"""Constructing a pushdown automaton from a context-free grammar.

The standard construction produces a one-state automaton accepting by empty
stack. The initial stack symbol is the start variable, and delta has two
kinds of entry:

    for each production A -> alpha:   (q, eps, A) -> (q, alpha)
    for each terminal a:              (q, a,   a) -> (q, eps)

The automaton simulates a leftmost derivation. The stack holds the
unexpanded part of the sentential form: expanding a variable replaces it with
the right-hand side of a production, and matching a terminal removes it from
both the stack and the input at once. The input is accepted exactly when the
whole sentential form has been derived and consumed, which is when the stack
empties.

The construction follows Hopcroft, Motwani and Ullman (2007).

A variable with more than one production gives more than one transition on
the same configuration, so the automaton is non-deterministic whatever the
grammar. That is a property of the construction, not of the grammar: the
Newick grammar is parsed deterministically by recursive descent once
left-factored, and the two facts are reported side by side in Chapter IV
rather than one being presented as contradicting the other.
"""

from __future__ import annotations

from src.grammar import EPSILON as GRAMMAR_EPSILON
from src.grammar import Grammar, is_variable
from src.pda import BY_EMPTY_STACK, EPSILON, PDA, Transition

STATE = "q"  # the single state of the constructed automaton

# The lexer reports a token's class (LPAREN, NAME, ...); the grammar writes
# its terminals as the characters themselves plus 'name' and 'number'. The
# automaton reads the grammar's terminals, so a token stream must be mapped
# across before it can be fed to one.
TOKEN_TO_TERMINAL = {
    "LPAREN": "(",
    "RPAREN": ")",
    "COMMA": ",",
    "COLON": ":",
    "SEMI": ";",
    "NAME": "name",
    "NUMBER": "number",
}


def token_terminals(tokens) -> list[str]:
    """Map a lexer token stream onto the terminals of the Newick grammar."""
    return [TOKEN_TO_TERMINAL[t.kind] for t in tokens]


def cfg_to_pda(grammar: Grammar) -> PDA:
    """Build the one-state PDA that accepts the language of `grammar`."""
    transitions: list[Transition] = []
    terminals: set[str] = set()

    for variable, rhss in grammar.productions.items():
        for rhs in rhss:
            # (q, eps, A) -> (q, alpha). The empty right-hand side simply pops.
            transitions.append(
                Transition(STATE, EPSILON, variable, STATE, tuple(rhs))
            )
            for symbol in rhs:
                if not is_variable(symbol):
                    terminals.add(symbol)

    for terminal in sorted(terminals):
        # (q, a, a) -> (q, eps)
        transitions.append(Transition(STATE, terminal, terminal, STATE, ()))

    return PDA(
        states={STATE},
        input_alphabet=terminals,
        stack_alphabet=set(grammar.variables) | terminals,
        transitions=transitions,
        start_state=STATE,
        start_stack=grammar.start,
        accepting=set(),
        acceptance=BY_EMPTY_STACK,
    )


def report(grammar: Grammar, tokens: list[str] | None = None) -> str:
    """The construction, its classification, and a trace if tokens are given."""
    automaton = cfg_to_pda(grammar)
    lines = [
        "--- grammar",
        "\n".join("    " + l for l in str(grammar).split("\n")),
        "--- constructed automaton",
        "\n".join("    " + l for l in automaton.describe().split("\n")),
        "--- transitions",
    ]
    for t in automaton.transitions:
        lines.append(f"    {t}")

    if tokens is not None:
        lines.append("--- simulation, accepting by empty stack")
        lines.append("\n".join("    " + l for l in automaton.trace(tokens).split("\n")))

        by_final = automaton.to_final_state_acceptance()
        lines.append("--- the same input, accepting by final state")
        lines.append(
            "\n".join("    " + l for l in by_final.trace(tokens).split("\n"))
        )

    return "\n".join(lines)


if __name__ == "__main__":
    import sys

    from src.grammar import load_grammar
    from src.lexer import tokenize

    if len(sys.argv) not in (2, 3):
        print("usage: python -m src.cfg_to_pda <grammar file> [newick file]")
        raise SystemExit(2)

    grammar = load_grammar(sys.argv[1])

    tokens = None
    if len(sys.argv) == 3:
        from pathlib import Path

        text = Path(sys.argv[2]).read_text(encoding="utf-8")
        tokens = token_terminals(tokenize(text))

    print(report(grammar, tokens))
