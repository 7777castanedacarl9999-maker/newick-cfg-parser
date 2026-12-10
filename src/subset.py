"""Subset construction (Rabin & Scott, 1959) and the automaton-built lexer.

`subset_construction` converts an epsilon-NFA into an equivalent DFA. Each
DFA state is the epsilon-closure of a set of NFA states; from a DFA state S
on symbol a the DFA moves to ECLOSE(move(S, a)). Only subsets reachable from
ECLOSE({q0}) are built, so the exponential worst case is not paid unless the
language demands it. Every step is recorded so the conversion can be shown
as a table, not only its result.

The lexer at the end of this module is the Prelim pipeline in one place:

    token regexes --Thompson--> combined eps-NFA --subset--> DFA
                  --partition refinement (src.dfa_min)--> minimal DFA
                  --maximal munch--> token stream

It is checked against the hand-written scanner in src.lexer, token for
token, by `python -m src.main --lexdfa` and by the test runner.
"""

from __future__ import annotations

from dataclasses import dataclass

from src.dfa_min import DFA, minimise
from src.lexer import LexicalError, Token
from src.regex_nfa import NFA, combined_nfa, compress_symbols, thompson

DEAD = "∅"


@dataclass
class SubsetStep:
    source: str
    symbol: str
    moved: frozenset[int]
    closure: frozenset[int]
    target: str
    new: bool


def _name(states: frozenset[int]) -> str:
    return "{" + ",".join(str(s) for s in sorted(states)) + "}"


def subset_construction(nfa: NFA, alphabet: set[str] | None = None) -> tuple[DFA, list[SubsetStep], dict[str, frozenset[int]]]:
    """Return the DFA, the construction steps, and the DFA-state -> NFA-subset map.

    Transitions to the empty set are left undefined (an implicit dead state),
    which `DFA.move` already treats as rejection.
    """
    symbols = sorted(alphabet if alphabet is not None else nfa.alphabet)
    start_set = nfa.epsilon_closure({nfa.start})
    names = {start_set: _name(start_set)}
    subsets = {names[start_set]: start_set}
    worklist = [start_set]
    transitions: dict[tuple[str, str], str] = {}
    steps: list[SubsetStep] = []

    while worklist:
        current = worklist.pop(0)
        for symbol in symbols:
            moved = frozenset(nfa.move(current, symbol))
            if not moved:
                continue
            closure = nfa.epsilon_closure(set(moved))
            new = closure not in names
            if new:
                names[closure] = _name(closure)
                subsets[names[closure]] = closure
                worklist.append(closure)
            transitions[(names[current], symbol)] = names[closure]
            steps.append(SubsetStep(names[current], symbol, moved, closure, names[closure], new))

    dfa = DFA(
        states=set(subsets),
        alphabet=set(symbols),
        transitions=transitions,
        start=names[start_set],
        accepting={name for name, s in subsets.items() if s & nfa.accepting},
    )
    return dfa, steps, subsets


def rename(dfa: DFA, prefix: str = "D") -> tuple[DFA, dict[str, str]]:
    """Give DFA states short names D0, D1, ... in breadth-first order."""
    order = [dfa.start]
    seen = {dfa.start}
    i = 0
    while i < len(order):
        state = order[i]
        i += 1
        for symbol in sorted(dfa.alphabet):
            target = dfa.move(state, symbol)
            if target is not None and target not in seen:
                seen.add(target)
                order.append(target)
    for state in sorted(dfa.states - seen):
        order.append(state)
    mapping = {old: f"{prefix}{k}" for k, old in enumerate(order)}
    renamed = DFA(
        states=set(mapping.values()),
        alphabet=set(dfa.alphabet),
        transitions={(mapping[s], a): mapping[t] for (s, a), t in dfa.transitions.items()},
        start=mapping[dfa.start],
        accepting={mapping[s] for s in dfa.accepting},
    )
    return renamed, mapping


def subset_table(dfa: DFA, steps: list[SubsetStep], subsets: dict[str, frozenset[int]],
                 limit: int = 40) -> str:
    renamed, mapping = rename(dfa)
    lines = ["  DFA state  = NFA subset (epsilon-closure)"]
    for old, new in sorted(mapping.items(), key=lambda kv: int(kv[1][1:])):
        mark = "*" if old in dfa.accepting else " "
        lines.append(f"  {mark}{new:<9} = {old}")
    lines.append("")
    lines.append("  from  symbols   move(S,a)            ECLOSE(move)              to   new?")
    groups: list[tuple[str, set[str], frozenset, frozenset, str, bool]] = []
    for step in steps:
        for g in groups:
            if g[0] == step.source and g[2] == step.moved and g[3] == step.closure:
                g[1].add(step.symbol)
                break
        else:
            groups.append((step.source, {step.symbol}, step.moved, step.closure, step.target, step.new))
    for k, (source, symbols, moved, closure, target, new) in enumerate(groups):
        if k >= limit:
            lines.append(f"  ... {len(groups) - limit} more rows")
            break
        lines.append(
            f"  {mapping[source]:<4}  {compress_symbols(symbols):<8}  {_name(moved):<20} "
            f"{_name(closure):<24}  {mapping[target]:<4} {'yes' if new else ''}"
        )
    return "\n".join(lines)


# -- the token specification and the automaton-built lexer -------------------

LETTERS = "a-zA-Z"
TOKEN_SPECS: list[tuple[str, str]] = [
    ("LPAREN", r"\("),
    ("RPAREN", r"\)"),
    ("COMMA", ","),
    ("COLON", ":"),
    ("SEMI", ";"),
    ("NUMBER", r"[0-9]+(\.[0-9]+)?"),
    ("NAME", r"[a-zA-Z0-9_\-]+"),
]
ALPHABET = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-().,:;")


class AutomatonLexer:
    """A maximal-munch scanner driven by the minimised subset-construction DFA."""

    def __init__(self, specs: list[tuple[str, str]] = TOKEN_SPECS) -> None:
        self.nfa = combined_nfa(specs)
        dfa, self.steps, self.subsets = subset_construction(self.nfa, ALPHABET)
        # Which token each DFA state accepts: the highest-priority NFA tag inside it.
        self.token_of: dict[str, str] = {}
        for name, subset in self.subsets.items():
            tags = [self.nfa.tags[s] for s in subset if s in self.nfa.tags]
            if tags:
                self.token_of[name] = min(tags)[1]
        self.dfa = dfa
        # Minimise per token class: states accepting different tokens must
        # not merge, so the initial partition separates them by token kind.
        self.minimal, self.partitions = _minimise_tagged(dfa, self.token_of)

    def tokenize(self, text: str) -> list[Token]:
        source = text.strip()
        tokens: list[Token] = []
        i = 0
        dfa, token_of = self.minimal.dfa, self.minimal.token_of
        while i < len(source):
            state = dfa.start
            j = i
            last_kind, last_end = None, i
            while j < len(source):
                state = dfa.move(state, source[j])
                if state is None:
                    break
                j += 1
                if state in token_of:
                    last_kind, last_end = token_of[state], j
            if last_kind is None:
                char = source[i]
                if char == ".":
                    raise LexicalError(char, i, "a decimal point may appear only inside a number")
                if char.isspace():
                    raise LexicalError(char, i, "whitespace may not appear inside a tree; "
                                       "a label may not contain a space")
                raise LexicalError(char, i)
            tokens.append(Token(last_kind, source[i:last_end], i))
            i = last_end
        return tokens


@dataclass
class _Tagged:
    dfa: DFA
    token_of: dict[str, str]


def _minimise_tagged(dfa: DFA, token_of: dict[str, str]) -> tuple[_Tagged, list]:
    """Partition refinement where the first partition is by accepted token kind.

    src.dfa_min.minimise starts from {accepting, non-accepting}; a lexer DFA
    has several kinds of accepting state, so each kind gets its own initial
    block. The refinement loop itself is the one in src.dfa_min, reused by
    encoding the kind into the accepting set one kind at a time and
    intersecting the resulting partitions.
    """
    kinds = sorted(set(token_of.values()))
    live = dfa.reachable()
    blocks: dict[tuple, set[str]] = {}
    for state in live:
        blocks.setdefault((token_of.get(state),), set()).add(state)
    partition = list(blocks.values())
    history = [[set(b) for b in partition]]
    symbols = sorted(dfa.alphabet)
    while True:
        block_of = {s: i for i, b in enumerate(partition) for s in b}
        refined: list[set[str]] = []
        for block in partition:
            groups: dict[tuple, set[str]] = {}
            for state in block:
                signature = tuple(block_of.get(dfa.move(state, a)) for a in symbols)
                groups.setdefault(signature, set()).add(state)
            refined.extend(groups.values())
        if len(refined) == len(partition):
            break
        partition = refined
        history.append([set(b) for b in partition])

    name = {}
    for k, block in enumerate(sorted(partition, key=lambda b: (dfa.start not in b, min(b)))):
        for state in block:
            name[state] = f"M{k}"
    transitions = {}
    for (s, a), t in dfa.transitions.items():
        if s in name and t in name:
            transitions[(name[s], a)] = name[t]
    minimal = DFA(
        states=set(name.values()),
        alphabet=set(dfa.alphabet),
        transitions=transitions,
        start=name[dfa.start],
        accepting={name[s] for s in live if s in token_of},
    )
    minimal_tokens = {name[s]: k for s, k in token_of.items() if s in name}
    _ = kinds
    return _Tagged(minimal, minimal_tokens), history


def report_regex(pattern: str, samples: list[str] | None = None) -> str:
    """Regex -> eps-NFA -> DFA -> minimal DFA for one pattern, step by step."""
    nfa = thompson(pattern)
    dfa, steps, subsets = subset_construction(nfa)
    renamed, _ = rename(dfa)
    minimal, history = minimise(renamed)
    lines = [
        f"regular expression : {pattern}",
        "",
        "--- 1. Thompson's construction (epsilon-NFA)",
        "\n".join("    " + l for l in nfa.describe().split("\n")),
        "",
        f"    epsilon-closure of the start state {{{nfa.start}}} = "
        f"{_name(nfa.epsilon_closure({nfa.start}))}",
        "",
        "--- 2. Subset construction",
        subset_table(dfa, steps, subsets),
        "",
        "--- 3. Minimisation by partition refinement",
    ]
    for k, partition in enumerate(history):
        blocks = "  ".join("{" + ",".join(sorted(b)) + "}" for b in partition)
        lines.append(f"    P{k}: {blocks}")
    lines += [
        f"    states: eps-NFA {len(nfa.states)} -> DFA {len(dfa.states)} -> minimal {len(minimal.states)}",
        "",
        "--- 4. The three machines agree",
    ]
    for sample in samples or []:
        verdicts = (nfa.accepts(sample), dfa.accepts(sample), minimal.accepts(sample))
        same = "agree" if len(set(verdicts)) == 1 else "DISAGREE"
        lines.append(f"    {sample!r:<12} NFA {verdicts[0]!s:<5} DFA {verdicts[1]!s:<5} "
                     f"min {verdicts[2]!s:<5} {same}")
    return "\n".join(lines)


def equivalence_check(pattern: str, alphabet: list[str], max_length: int) -> tuple[int, int]:
    """Exhaustively compare NFA, DFA and minimal DFA on all strings up to a length.

    Returns (strings checked, disagreements). Corroborating evidence, not a
    proof: the proof is the construction argument (Rabin & Scott, 1959).
    """
    from itertools import product

    nfa = thompson(pattern)
    dfa, _, _ = subset_construction(nfa)
    minimal, _ = minimise(rename(dfa)[0])
    checked = disagreements = 0
    for length in range(max_length + 1):
        for combo in product(alphabet, repeat=length):
            text = "".join(combo)
            checked += 1
            if len({nfa.accepts(text), dfa.accepts(text), minimal.accepts(text)}) != 1:
                disagreements += 1
    return checked, disagreements
