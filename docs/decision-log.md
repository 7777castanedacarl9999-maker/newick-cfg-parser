# Decision Log

Every change to the grammar, the supported subset, the algorithms or the scope
goes here. The guidelines require that the title, problem, language class and
algorithms are not changed without instructor approval, and an approved change
needs an entry below.

| Date | Decision | Reason | Approved by | Affects |
| --- | --- | --- | --- | --- |
| September 2026 (day not recorded) | Leaves must have a name | Removes an ambiguity in the Leaf rule | — | `grammar.py`, all invalid trees of the empty-branch type |
| 2026-10-22 | `eps` is the reserved empty-string marker | `A -> e` could mean ε or the terminal `e` | **Needs instructor confirmation** | `GRAM-E01`–`E03`, `GRAM-P02`, `GRAM-V03`, `GRAM-L02`, `grammar.py` |
| 2026-10-22 | An undefined variable makes a grammar invalid; a defined but useless one does not | `GRAM-I04` rejects, `GRAM-S01`/`S02` accept — the rule separates them | **Needs instructor confirmation** | `grammar.py`, `GRAM-A01`/`A02`/`F02`/`F03`/`F04`/`V03` |
| 2026-12-10 | Comparison treats trees as rooted; polytomies are hard; leaf labels must be unique | Chapter I fixes trees as rooted; a hard polytomy is the literal reading of the Newick string | Group decision (within approved scope) | `mast.py`, `data/comparison-expected.csv` |
| 2026-12-10 | A number followed by a name character after a decimal point is two tokens (`1.5a` = NUMBER `1.5`, NAME `a`) | The hand lexer produced NAME `1.5a`, which contains `.`, a character the NAME pattern excludes; found by the automaton-lexer cross-check | Group decision (bug fix, no change to the language) | `lexer.py` |
|  |  |  |  |  |

### 2026-10-22 — Grammar file conventions

**What changed.** Two conventions were written down in
`grammar-file-format.md`, and the grammar files were edited to follow them.

1. The empty string is written `eps`, which is reserved. The ε files previously
   wrote `A -> e`, which could be read as the terminal `e`. Under that reading
   none of the three ε files contained a nullable variable.
2. A variable used on a right side with no production of its own makes the
   grammar invalid. A variable that has productions but is non-generating or
   unreachable is valid, and the useless-symbol stage removes it.

**Why.** Rule 2 resolves a contradiction. `GRAM-I04` (`S -> A`, no `A` rule)
expected Reject, while `GRAM-V03` had undefined `BranchSet` and `Leaf` and
expected Accept. The same property cannot decide both ways.

**Consequences.** `GRAM-V03` was completed so every variable is defined, and
`GRAM-A01`, `A02`, `F02`, `F03` and `F04` were completed the same way — they
were fragments that rule 2 would have rejected, though each still tests exactly
what it did before. `GRAM-I04` keeps its undefined variable, which is its
purpose.

**Open.** Both rules are group decisions, not facts. `grammar-file-format.md`
section 4 lists the alternatives if Mr. Urocay prefers a different treatment.

### 2026-10-22 — Comparison pairs 7–12 replaced

**What changed.** `COMP-07` through `COMP-12` were byte-identical copies of
`COMP-01` through `COMP-06`. They were replaced with six new scenarios: subset
leaf set, partial leaf overlap, relocated subtree, no agreement on the same
leaf set, differing internal labels, and balanced versus caterpillar.

**Why.** The Final Term needs 12 distinct pairs for the agreement-subtree
engine. Duplicates would have tested six cases twice and reported it as twelve.

**Consequences.** The manifest descriptions for those twelve files were
updated. Expected results still need to be written by hand, from the
specification, before the engine runs.

### 2026-12-10 — Comparison conventions

**What changed.** The agreement-subtree engine was specified before it was
written: trees are rooted (as Chapter I fixes), child order, branch lengths
and internal labels are ignored, and a polytomy is hard, so the star
`(A,B,C)` does not agree with the resolved `((A,B),C)`. A tree with a
repeated leaf label is reported as an error.

**Why.** `docs/comparison-expected-results.md` showed that the rooted and
unrooted readings give different answers for `COMP-09`. Under the hard
reading `COMP-05` (resolved against star) has an agreement subtree of 2.

**Consequences.** Expected sizes for all twelve pairs were written into
`data/comparison-expected.csv` and committed before `src/mast.py` existed.

### 2026-12-10 — Lexer fix found by the automaton cross-check

**What changed.** `src/lexer.py` no longer extends a number that has a
decimal part into a name. `1.5a` now scans as NUMBER `1.5`, NAME `a`.

**Why.** The automaton lexer, built from the token regular expressions by
Thompson's construction, subset construction and minimisation, disagreed
with the hand-written lexer on this input. The regex for NAME excludes `.`,
so the hand lexer was wrong. The language accepted by the parser does not
change: both scans are rejected by the parser, at the same position.

**Consequences.** After the fix the two lexers agree on all 84 tree files
and on 100,000 random strings over the alphabet plus space and `#`. The
agreement is now a permanent check in `tests/run_tests.py`.

## Entry format

For anything larger than a one-line change, write it out:

### YYYY-MM-DD — short title

**What changed.** The rule, module or scope item, before and after.

**Why.** The problem it fixes, with the test or example that exposed it.

**Approved by.** Instructor, or "group decision" for anything inside the
approved scope.

**Consequences.** Files, tests and paper sections that must be updated.
