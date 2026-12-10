"""Lexical analysis: a Newick string to a stream of positioned tokens.

The supported alphabet is the letters, the digits, and ( ) , : ; . _ and -.
Any other character is a lexical error, reported with its position. This is
the stage that rejects a label containing a space, a hash, an at sign, a
quoted label or a bracketed comment: those characters produce no token at
all, so the parser is never reached.

Seven token classes, matching the terminals of the grammar:

    LPAREN  (        COMMA  ,        SEMI  ;        NAME    letters, digits, _ -
    RPAREN  )        COLON  :                       NUMBER  unsigned decimal

A NUMBER is a run of digits, optionally followed by one '.' and more digits.
It is unsigned: the '-' is a NAME character, which is why 'A:-1;' fails - the
lexer reads '-1' as a NAME and the parser then finds a NAME where a NUMBER
was required. A second '.' likewise ends the number, leaving a bare '.' that
starts no token, which is what rejects 'A:1.2.3;'.
"""

from __future__ import annotations

from dataclasses import dataclass

LPAREN = "LPAREN"
RPAREN = "RPAREN"
COMMA = "COMMA"
COLON = "COLON"
SEMI = "SEMI"
NAME = "NAME"
NUMBER = "NUMBER"

PUNCTUATION = {
    "(": LPAREN,
    ")": RPAREN,
    ",": COMMA,
    ":": COLON,
    ";": SEMI,
}

NAME_CHARS = set(
    "abcdefghijklmnopqrstuvwxyz"
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    "0123456789"
    "_-"
)
DIGITS = set("0123456789")


@dataclass(frozen=True)
class Token:
    """One token, with the position it began at (0-based, in the trimmed input)."""

    kind: str
    text: str
    position: int

    def __str__(self) -> str:
        return f"{self.kind}({self.text!r}) at {self.position}"


class LexicalError(Exception):
    """A character outside the alphabet, reported with its position."""

    def __init__(self, character: str, position: int, reason: str = "") -> None:
        self.character = character
        self.position = position
        detail = f": {reason}" if reason else ""
        super().__init__(
            f"lexical error at position {position}: "
            f"character {character!r} is not in the alphabet{detail}"
        )


def tokenize(text: str) -> list[Token]:
    """Return the token stream for `text`, or raise LexicalError.

    Leading and trailing whitespace is trimmed before scanning, so a file
    saved with a trailing newline is not penalised for it. Whitespace *inside*
    the input is an error, because the space is not in the alphabet and a
    label may not contain one.
    """
    source = text.strip()
    tokens: list[Token] = []
    i = 0

    while i < len(source):
        char = source[i]

        if char in PUNCTUATION:
            tokens.append(Token(PUNCTUATION[char], char, i))
            i += 1
            continue

        if char in DIGITS:
            start = i
            while i < len(source) and source[i] in DIGITS:
                i += 1
            # One decimal point, and only if digits follow it.
            has_point = False
            if (
                i < len(source)
                and source[i] == "."
                and i + 1 < len(source)
                and source[i + 1] in DIGITS
            ):
                has_point = True
                i += 1
                while i < len(source) and source[i] in DIGITS:
                    i += 1
            # A letter, underscore or hyphen touching the digits makes this a
            # name, not a number: '1e-5' is the name '1e-5', not a number.
            # Not after a decimal point, though: '.' is not a name character,
            # so '1.5a' is NUMBER '1.5' then NAME 'a' (maximal munch), as the
            # automaton-built lexer in src.subset derives from the regexes.
            if not has_point and i < len(source) and source[i] in NAME_CHARS:
                while i < len(source) and source[i] in NAME_CHARS:
                    i += 1
                tokens.append(Token(NAME, source[start:i], start))
            else:
                tokens.append(Token(NUMBER, source[start:i], start))
            continue

        if char in NAME_CHARS:
            start = i
            while i < len(source) and source[i] in NAME_CHARS:
                i += 1
            tokens.append(Token(NAME, source[start:i], start))
            continue

        if char == ".":
            raise LexicalError(
                char, i, "a decimal point may appear only inside a number"
            )

        if char.isspace():
            raise LexicalError(
                char, i, "whitespace may not appear inside a tree; "
                "a label may not contain a space"
            )

        raise LexicalError(char, i)

    return tokens


def describe(tokens: list[Token]) -> str:
    """The token stream as a readable line, for the paper's screenshots."""
    return " ".join(f"{t.kind}:{t.text}" for t in tokens)


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        print("usage: python -m src.lexer <newick file>")
        raise SystemExit(2)

    from pathlib import Path

    try:
        print(describe(tokenize(Path(sys.argv[1]).read_text(encoding="utf-8"))))
    except LexicalError as exc:
        print(exc)
        raise SystemExit(1)
