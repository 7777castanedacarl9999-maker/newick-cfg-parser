# Grammar File Format

The format every `data/grammars/GRAM-*.txt` file follows, and the rules the
grammar loader (`src/grammar.py`) applies when reading one.

This file exists because two of these rules are decisions, not facts. They were
chosen to remove contradictions in the dataset, and they must be stated in
Chapter 3 alongside the formal specification.

## 1. Syntax

One production per line:

```
S -> A B
A -> a | b
```

- `->` separates the left side from the right side. A line without it is a
  syntax error.
- `|` separates alternatives on one right side.
- Symbols are separated by spaces.
- An uppercase initial letter marks a variable; anything else is a terminal.
- The left side of the **first** line is the start variable.
- Blank lines are ignored. A file with no productions is a syntax error.

## 2. The empty string

**The empty string is written `eps`.**

`eps` is reserved. No grammar in this dataset may use `eps` as a terminal, and
the loader treats it as ε wherever it appears on a right side.

```
A -> eps          A is nullable
```

This had to be decided. The ε-production files previously wrote `A -> e`, which
is unreadable: `e` is a perfectly good terminal, so `A -> e` could mean "A
derives the empty string" or "A derives the letter e". Under the first reading
`GRAM-E01` has a nullable variable; under the second it has none and the whole
ε-elimination group tests nothing. A reserved word removes the ambiguity.

## 3. Undefined variables

**A variable that appears on a right side but has no production of its own
makes the grammar invalid.** The loader rejects the file and names the
variable.

This is the rule that separates two cases the dataset would otherwise treat
inconsistently:

| Case | Example | Result |
| --- | --- | --- |
| Variable has **no** productions | `S -> A` with no `A` rule | **Reject** — syntax error |
| Variable has productions but generates nothing | `S -> A`, `A -> A a` | **Accept** — then removed as a useless symbol |
| Variable has productions but is unreachable | `S -> a`, `A -> b` | **Accept** — then removed as a useless symbol |

The distinction is deliberate. An undefined variable means the grammar file is
incomplete — the author left something out. A non-generating or unreachable
variable is a well-formed grammar that happens to contain dead weight, and
removing it is exactly what the useless-symbol elimination stage demonstrates.
Rejecting the second case would leave that stage with nothing to run on.

`GRAM-I04` tests the first row. `GRAM-S02` and `GRAM-S01` test the second and
third.

## 4. Alternative rules the group could adopt instead

If the instructor prefers a different treatment, change it here, in the Chapter
3 specification, and in `decision-log.md` together:

- **Treat an undefined variable as a non-generating variable** (accept, then
  eliminate). Simpler loader, but then `GRAM-I04` is no longer an invalid-CFG
  case and needs replacing.
- **Require an explicit declaration** of the variable and terminal sets at the
  top of each file. Closer to the formal G = (V, T, P, S) definition, but every
  grammar file must be rewritten.
