"""Pushdown automaton: definition, simulation, and both acceptance conditions.

A pushdown automaton is the seven-tuple

    M = (Q, Sigma, Gamma, delta, q0, Z0, F)

with Q the states, Sigma the input alphabet, Gamma the stack alphabet, delta
the transition function, q0 the start state, Z0 the initial stack symbol and
F the accepting states. The transition function maps a state, an input symbol
or the empty string, and a stack symbol to a set of pairs, each a next state
and a string of stack symbols replacing the symbol removed from the top.

The definition follows Hopcroft, Motwani and Ullman (2007).

Simulation is a breadth-first search over configurations, because the
automaton built from a context-free grammar is non-deterministic: a variable
with more than one production yields more than one transition on the same
configuration. Each step is recorded as an instantaneous description, the
triple (state, remaining input, stack), so the trace can be printed.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass

EPSILON = ""  # the empty input symbol, and the empty stack string


@dataclass(frozen=True)
class Transition:
    """One entry of delta: (state, input, stack top) -> (next state, replacement)."""

    state: str
    read: str          # EPSILON for a transition that consumes no input
    pop: str           # the stack symbol removed from the top
    next_state: str
    push: tuple[str, ...]   # replaces `pop`, leftmost symbol ends up on top

    def __str__(self) -> str:
        read = "eps" if self.read == EPSILON else self.read
        push = "eps" if not self.push else " ".join(self.push)
        return f"({self.state}, {read}, {self.pop}) -> ({self.next_state}, {push})"


@dataclass(frozen=True)
class Configuration:
    """An instantaneous description: where the automaton is at one instant."""

    state: str
    position: int             # how much of the input has been consumed
    stack: tuple[str, ...]    # leftmost symbol is the top

    def describe(self, tokens: list[str]) -> str:
        remaining = " ".join(tokens[self.position :]) or "eps"
        stack = " ".join(self.stack) or "eps"
        return f"({self.state}, {remaining}, {stack})"


# Acceptance conditions.
BY_FINAL_STATE = "final state"
BY_EMPTY_STACK = "empty stack"


class PDA:
    """A pushdown automaton."""

    def __init__(
        self,
        states: set[str],
        input_alphabet: set[str],
        stack_alphabet: set[str],
        transitions: list[Transition],
        start_state: str,
        start_stack: str,
        accepting: set[str],
        acceptance: str = BY_EMPTY_STACK,
    ) -> None:
        self.states = states
        self.input_alphabet = input_alphabet
        self.stack_alphabet = stack_alphabet
        self.transitions = transitions
        self.start_state = start_state
        self.start_stack = start_stack
        self.accepting = accepting
        self.acceptance = acceptance

        # delta indexed by (state, read, pop), for the simulator.
        self._delta: dict[tuple[str, str, str], list[Transition]] = {}
        for t in transitions:
            self._delta.setdefault((t.state, t.read, t.pop), []).append(t)

    # -- determinism ---------------------------------------------------

    def is_deterministic(self) -> bool:
        """True when no configuration offers a choice of moves.

        A PDA is deterministic when delta(q, a, X) holds at most one move for
        every (q, a, X), and when delta(q, eps, X) is non-empty there is no
        move on any input symbol for that (q, X).
        """
        for key, moves in self._delta.items():
            if len(moves) > 1:
                return False
        for (state, read, pop), moves in self._delta.items():
            if read != EPSILON:
                continue
            for symbol in self.input_alphabet:
                if (state, symbol, pop) in self._delta:
                    return False
        return True

    def classify(self) -> str:
        return "DPDA (deterministic)" if self.is_deterministic() else "NPDA (non-deterministic)"

    # -- simulation ----------------------------------------------------

    def _moves(self, config: Configuration, tokens: list[str]) -> list[tuple[Transition, Configuration]]:
        """Every configuration reachable from `config` in one step."""
        if not config.stack:
            return []

        top = config.stack[0]
        rest = config.stack[1:]
        out: list[tuple[Transition, Configuration]] = []

        # Transitions that consume no input.
        for t in self._delta.get((config.state, EPSILON, top), []):
            out.append(
                (t, Configuration(t.next_state, config.position, t.push + rest))
            )

        # Transitions that consume the next token.
        if config.position < len(tokens):
            symbol = tokens[config.position]
            for t in self._delta.get((config.state, symbol, top), []):
                out.append(
                    (
                        t,
                        Configuration(
                            t.next_state, config.position + 1, t.push + rest
                        ),
                    )
                )

        return out

    def accepts_configuration(self, config: Configuration, tokens: list[str]) -> bool:
        """True when `config` is an accepting halt under this automaton's condition."""
        if config.position != len(tokens):
            return False
        if self.acceptance == BY_EMPTY_STACK:
            return not config.stack
        return config.state in self.accepting

    def simulate(
        self, tokens: list[str], max_steps: int = 200_000
    ) -> tuple[bool, list[Configuration], int]:
        """Breadth-first search for an accepting configuration.

        Returns whether the input is accepted, the trace of the accepting path
        (or the deepest path explored when it is rejected), and the number of
        configurations examined, which is one of the measurements reported in
        Chapter IV.
        """
        start = Configuration(self.start_state, 0, (self.start_stack,))
        queue: deque[tuple[Configuration, list[Configuration]]] = deque(
            [(start, [start])]
        )
        seen: set[Configuration] = {start}
        explored = 0
        deepest: list[Configuration] = [start]

        while queue and explored < max_steps:
            config, path = queue.popleft()
            explored += 1

            if len(path) > len(deepest):
                deepest = path

            if self.accepts_configuration(config, tokens):
                return True, path, explored

            for _, nxt in self._moves(config, tokens):
                if nxt not in seen:
                    seen.add(nxt)
                    queue.append((nxt, path + [nxt]))

        return False, deepest, explored

    def accepts(self, tokens: list[str]) -> bool:
        return self.simulate(tokens)[0]

    def max_stack_depth(self, tokens: list[str]) -> int:
        """The deepest stack reached on an accepting run, or on the search."""
        _, path, _ = self.simulate(tokens)
        return max((len(c.stack) for c in path), default=0)

    # -- conversion between acceptance conditions ----------------------

    def to_final_state_acceptance(self) -> "PDA":
        """An equivalent automaton accepting by final state.

        A new start state pushes a bottom marker below the original start
        symbol, and a new accepting state is entered exactly when the marker
        surfaces, which happens precisely when the original would have emptied
        its stack.
        """
        if self.acceptance == BY_FINAL_STATE:
            return self

        new_start = _fresh(self.states, "q_start")
        new_accept = _fresh(self.states | {new_start}, "q_accept")
        bottom = _fresh(self.stack_alphabet, "Z_bottom")

        transitions = list(self.transitions)
        transitions.append(
            Transition(new_start, EPSILON, bottom, self.start_state,
                       (self.start_stack, bottom))
        )
        for state in self.states:
            transitions.append(
                Transition(state, EPSILON, bottom, new_accept, ())
            )

        return PDA(
            states=self.states | {new_start, new_accept},
            input_alphabet=set(self.input_alphabet),
            stack_alphabet=self.stack_alphabet | {bottom},
            transitions=transitions,
            start_state=new_start,
            start_stack=bottom,
            accepting={new_accept},
            acceptance=BY_FINAL_STATE,
        )

    # -- display -------------------------------------------------------

    def describe(self) -> str:
        """The seven-tuple written out, as section 3.7 of the paper presents it."""
        read_symbols = sorted(self.input_alphabet)
        return (
            "M = (Q, Sigma, Gamma, delta, q0, Z0, F)\n"
            f"  Q      = {{ {', '.join(sorted(self.states))} }}\n"
            f"  Sigma  = {{ {', '.join(read_symbols)} }}\n"
            f"  Gamma  = {{ {', '.join(sorted(self.stack_alphabet))} }}\n"
            f"  q0     = {self.start_state}\n"
            f"  Z0     = {self.start_stack}\n"
            f"  F      = {{ {', '.join(sorted(self.accepting)) or '-'} }}\n"
            f"  accepts by: {self.acceptance}\n"
            f"  class     : {self.classify()}\n"
            f"  delta     : {len(self.transitions)} transitions"
        )

    def trace(self, tokens: list[str], limit: int = 40) -> str:
        """The run as a sequence of instantaneous descriptions."""
        accepted, path, explored = self.simulate(tokens)
        lines = [
            f"input    : {' '.join(tokens) or 'eps'}",
            f"result   : {'ACCEPTED' if accepted else 'REJECTED'} "
            f"by {self.acceptance}",
            f"explored : {explored} configurations",
            f"depth    : {max((len(c.stack) for c in path), default=0)} "
            f"(maximum stack)",
            "",
            "  step  (state, remaining input, stack)",
        ]
        shown = path if len(path) <= limit else path[: limit // 2]
        for i, config in enumerate(shown):
            lines.append(f"  {i:>4}  {config.describe(tokens)}")
        if len(path) > limit:
            lines.append(f"  ...   ({len(path) - limit} steps omitted)")
            for i, config in enumerate(path[-(limit // 2) :], start=len(path) - limit // 2):
                lines.append(f"  {i:>4}  {config.describe(tokens)}")
        return "\n".join(lines)


def _fresh(taken: set[str], preferred: str) -> str:
    """A name not already in `taken`."""
    if preferred not in taken:
        return preferred
    i = 1
    while f"{preferred}{i}" in taken:
        i += 1
    return f"{preferred}{i}"
