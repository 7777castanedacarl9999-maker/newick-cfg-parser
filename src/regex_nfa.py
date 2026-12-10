"""Regular expressions to epsilon-NFAs by Thompson's construction.

Supported syntax, in increasing precedence:

    r|s        union
    rs         concatenation
    r*  r+  r? Kleene star, one-or-more, optional
    (r)        grouping
    [a-z_]     character class with ranges (no negation)
    \\x         a literal metacharacter: \\( \\) \\| \\* \\+ \\? \\. \\[ \\] \\- \\\\
    .          a literal full stop (the Newick alphabet has no wildcard need)

Parsing is recursive descent over the regular-expression grammar

    Union   -> Concat ( '|' Concat )*
    Concat  -> Repeat Repeat*
    Repeat  -> Atom ( '*' | '+' | '?' )*
    Atom    -> char | class | '(' Union ')'

and Thompson's construction (Thompson, 1968) turns each node into an NFA
fragment with one start and one accepting state:

    symbol a   :  s --a--> f
    r s        :  r.f --eps--> s.s
    r | s      :  new s --eps--> r.s, s.s ;  r.f, s.f --eps--> new f
    r*         :  new s --eps--> r.s, new f ;  r.f --eps--> r.s, new f

r+ is built as r r* and r? as r | eps, so every construction uses only the
three primitive operations. A character class is a union of its symbols,
built as one fragment with one transition per symbol (equivalent to the
union of single-symbol fragments, with fewer states).
"""

from __future__ import annotations

from dataclasses import dataclass, field

EPS = "eps"


class RegexError(Exception):
    """A malformed regular expression, with the position of the fault."""

    def __init__(self, message: str, position: int) -> None:
        self.position = position
        super().__init__(f"regex error at position {position}: {message}")


# -- syntax tree ------------------------------------------------------------


@dataclass
class Sym:
    chars: frozenset[str]          # one symbol, or a class of symbols


@dataclass
class Cat:
    left: object
    right: object


@dataclass
class Alt:
    left: object
    right: object


@dataclass
class Star:
    inner: object


@dataclass
class Empty:
    pass


METACHARS = set("()|*+?[]\\")


class _RegexParser:
    def __init__(self, pattern: str) -> None:
        self.pattern = pattern
        self.pos = 0

    def peek(self) -> str | None:
        return self.pattern[self.pos] if self.pos < len(self.pattern) else None

    def take(self) -> str:
        char = self.pattern[self.pos]
        self.pos += 1
        return char

    def parse(self):
        if not self.pattern:
            raise RegexError("empty expression", 0)
        node = self.union()
        if self.peek() is not None:
            raise RegexError(f"unexpected {self.peek()!r}", self.pos)
        return node

    def union(self):
        node = self.concat()
        while self.peek() == "|":
            self.take()
            node = Alt(node, self.concat())
        return node

    def concat(self):
        if self.peek() in (None, "|", ")"):
            raise RegexError("an operand was expected", self.pos)
        node = self.repeat()
        while self.peek() not in (None, "|", ")"):
            node = Cat(node, self.repeat())
        return node

    def repeat(self):
        node = self.atom()
        while self.peek() in ("*", "+", "?"):
            op = self.take()
            if op == "*":
                node = Star(node)
            elif op == "+":
                node = Cat(node, Star(node))
            else:
                node = Alt(node, Empty())
        return node

    def atom(self):
        char = self.peek()
        if char is None:
            raise RegexError("unexpected end of expression", self.pos)
        if char == "(":
            start = self.pos
            self.take()
            node = self.union()
            if self.peek() != ")":
                raise RegexError("unbalanced '('", start)
            self.take()
            return node
        if char == "[":
            return self.char_class()
        if char in "*+?":
            raise RegexError(f"{char!r} has nothing to repeat", self.pos)
        if char in ")]":
            raise RegexError(f"unbalanced {char!r}", self.pos)
        if char == "\\":
            self.take()
            if self.peek() is None:
                raise RegexError("dangling escape", self.pos - 1)
            return Sym(frozenset(self.take()))
        return Sym(frozenset(self.take()))

    def char_class(self):
        start = self.pos
        self.take()  # '['
        chars: set[str] = set()
        while self.peek() is not None and self.peek() != "]":
            char = self.take()
            if char == "\\":
                if self.peek() is None:
                    break
                char = self.take()
            if self.peek() == "-" and self.pos + 1 < len(self.pattern) and self.pattern[self.pos + 1] != "]":
                self.take()
                end = self.take()
                if end == "\\":
                    end = self.take()
                if ord(end) < ord(char):
                    raise RegexError(f"bad range {char}-{end}", self.pos - 3)
                chars.update(chr(c) for c in range(ord(char), ord(end) + 1))
            else:
                chars.add(char)
        if self.peek() != "]":
            raise RegexError("unterminated character class", start)
        self.take()
        if not chars:
            raise RegexError("empty character class", start)
        return Sym(frozenset(chars))


def parse_regex(pattern: str):
    return _RegexParser(pattern).parse()


# -- epsilon-NFA --------------------------------------------------------------


@dataclass
class NFA:
    """An epsilon-NFA, N = (Q, Sigma, delta, q0, F), delta to sets of states."""

    states: set[int] = field(default_factory=set)
    alphabet: set[str] = field(default_factory=set)
    delta: dict[tuple[int, str], set[int]] = field(default_factory=dict)
    start: int = 0
    accepting: set[int] = field(default_factory=set)
    # For a combined lexer NFA: accepting state -> (priority, token kind)
    tags: dict[int, tuple[int, str]] = field(default_factory=dict)

    def add(self, source: int, symbol: str, target: int) -> None:
        self.states.update((source, target))
        if symbol != EPS:
            self.alphabet.add(symbol)
        self.delta.setdefault((source, symbol), set()).add(target)

    def epsilon_closure(self, states: set[int]) -> frozenset[int]:
        """All states reachable by zero or more epsilon moves."""
        closure = set(states)
        stack = list(states)
        while stack:
            state = stack.pop()
            for target in self.delta.get((state, EPS), ()):
                if target not in closure:
                    closure.add(target)
                    stack.append(target)
        return frozenset(closure)

    def move(self, states: frozenset[int], symbol: str) -> set[int]:
        result: set[int] = set()
        for state in states:
            result |= self.delta.get((state, symbol), set())
        return result

    def accepts(self, text: str) -> bool:
        current = self.epsilon_closure({self.start})
        for symbol in text:
            current = self.epsilon_closure(self.move(current, symbol))
            if not current:
                return False
        return bool(current & self.accepting)

    def transition_count(self) -> int:
        return sum(len(t) for t in self.delta.values())

    def describe(self, limit: int = 60) -> str:
        lines = [
            "N = (Q, Sigma, delta, q0, F)",
            f"  |Q| = {len(self.states)}, |Sigma| = {len(self.alphabet)}, "
            f"transitions = {self.transition_count()}",
            f"  q0 = {self.start}, F = {sorted(self.accepting)}",
            "  delta:",
        ]
        grouped: dict[tuple[int, tuple[int, ...]], set[str]] = {}
        for (source, symbol), targets in self.delta.items():
            grouped.setdefault((source, tuple(sorted(targets))), set()).add(symbol)
        rows = sorted(grouped.items(), key=lambda kv: (kv[0][0], kv[0][1]))
        for k, ((source, targets), symbols) in enumerate(rows):
            if k >= limit:
                lines.append(f"    ... ({len(rows) - limit} more entries)")
                break
            lines.append(f"    ({source}, {compress_symbols(symbols)}) -> {list(targets)}")
        return "\n".join(lines)


def compress_symbols(symbols: set[str]) -> str:
    """Write a set of input symbols compactly, e.g. {0..9} as 0-9."""
    rest = set(symbols)
    parts = []
    for low, high in (("0", "9"), ("a", "z"), ("A", "Z")):
        span = {chr(c) for c in range(ord(low), ord(high) + 1)}
        if span <= rest:
            parts.append(f"{low}-{high}")
            rest -= span
    parts += sorted(rest)
    return " ".join(parts)


class _Builder:
    def __init__(self) -> None:
        self.nfa = NFA()
        self.counter = 0

    def new_state(self) -> int:
        state = self.counter
        self.counter += 1
        self.nfa.states.add(state)
        return state

    def build(self, node) -> tuple[int, int]:
        """Thompson fragment for `node`: returns (start, accept)."""
        if isinstance(node, Sym):
            s, f = self.new_state(), self.new_state()
            for char in sorted(node.chars):
                self.nfa.add(s, char, f)
            return s, f
        if isinstance(node, Empty):
            s, f = self.new_state(), self.new_state()
            self.nfa.add(s, EPS, f)
            return s, f
        if isinstance(node, Cat):
            s1, f1 = self.build(node.left)
            s2, f2 = self.build(node.right)
            self.nfa.add(f1, EPS, s2)
            return s1, f2
        if isinstance(node, Alt):
            s, f = self.new_state(), self.new_state()
            s1, f1 = self.build(node.left)
            s2, f2 = self.build(node.right)
            self.nfa.add(s, EPS, s1)
            self.nfa.add(s, EPS, s2)
            self.nfa.add(f1, EPS, f)
            self.nfa.add(f2, EPS, f)
            return s, f
        if isinstance(node, Star):
            s, f = self.new_state(), self.new_state()
            s1, f1 = self.build(node.inner)
            self.nfa.add(s, EPS, s1)
            self.nfa.add(s, EPS, f)
            self.nfa.add(f1, EPS, s1)
            self.nfa.add(f1, EPS, f)
            return s, f
        raise TypeError(node)


def thompson(pattern: str) -> NFA:
    """The epsilon-NFA of one regular expression."""
    builder = _Builder()
    start, accept = builder.build(parse_regex(pattern))
    builder.nfa.start = start
    builder.nfa.accepting = {accept}
    return builder.nfa


def combined_nfa(specs: list[tuple[str, str]]) -> NFA:
    """One epsilon-NFA for a list of (token kind, regex), highest priority first.

    A new start state has an epsilon move into each token's fragment, and
    each fragment's accepting state is tagged with its priority and kind, so
    that a DFA state containing several accepting NFA states can report the
    token that wins (the earliest in the list).
    """
    builder = _Builder()
    start = builder.new_state()
    nfa = builder.nfa
    for priority, (kind, pattern) in enumerate(specs):
        s, f = builder.build(parse_regex(pattern))
        nfa.add(start, EPS, s)
        nfa.accepting.add(f)
        nfa.tags[f] = (priority, kind)
    nfa.start = start
    return nfa
