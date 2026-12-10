# Newick CFG Parser — working context

Course project for Automata and Compiler Theories and Formal Languages
(CSP20253X), BSCS K31: Castañeda, Pineda, Robles. Python 3.11+.

A context-free-grammar-based parser that validates Newick-format phylogenetic
trees, with the full formal-language pipeline around it: grammar
simplification, Chomsky and Greibach normal forms, a pushdown automaton, and
DFA minimisation.

## Hard constraints

These come from the course guidelines and are not negotiable:

1. **No third-party library may implement the core logic.** No parser
   generator, no grammar library, no automata library. The lexer, parser,
   grammar transformations, PDA and DFA algorithms are written directly from
   their formal definitions, using the standard library only. The whole point
   is that the algorithms are visible in the source.
2. **The students write the algorithms.** Every member faces an individual
   oral examination on the modules they own. Explaining an algorithm, reviewing
   code, finding a bug, suggesting a test — all useful. Writing a module for
   them is not: it leaves them defending code they have never reasoned through,
   and the paper's section 3.12 discloses the code the assistant wrote.
3. **Expected test results are never edited to make a test pass.** They are
   derived from the specification before the program runs and recorded in
   `data/manifest.csv`. On a disagreement, fix the program, or amend the
   specification and record why in `docs/decision-log.md`.
4. **Everything runs from a clean clone.** No absolute paths, no machine-
   specific assumptions.

## The grammar

In `data/grammars/newick.txt`. Terminals are lowercase because an uppercase
initial means a variable.

```
Tree      -> Branch ;
Branch    -> Subtree Length
Subtree   -> Internal | Leaf
Internal  -> ( BranchSet ) OptName
Leaf      -> name
BranchSet -> Branch | Branch , BranchSet
OptName   -> name | eps
Length    -> : number | eps
```

Seven token classes: `(`  `)`  `,`  `:`  `;`  `name`  `number`.
`name` is letters, digits, `_`, `-`. `number` is unsigned digits with at most
one `.`.

Things that are easy to get wrong:

- **A leaf must be named.** `Leaf -> name` has no ε alternative. This is a
  logged decision, and it is what rejects `()` and `(,)`.
- **`number` is unsigned.** `-` belongs to names only, which is what rejects
  `A:-1`.
- **Not LL(1).** Both `BranchSet` alternatives start with `Branch`. The paper
  commits to left-factoring: `BranchSet -> Branch BranchSetTail` and
  `BranchSetTail -> , BranchSet | eps`. Keep the parser matching that.
- **`eps`** is the reserved empty-string marker in grammar files. No grammar
  may use it as a terminal.

`docs/newick-grammar.md` gives the test case that forces each production.

## Layout

```
data/manifest.csv     112 catalogued tests: id, path, category, what it
                      tests, expected result, source. The authority.
data/grammars/        newick.txt (the project grammar) + GRAM-*.txt fixtures
data/trees/           valid, boundary, invalid, generated, comparison, real
src/                  the modules (see below)
tests/run_tests.py    runs the manifest, compares actual against expected
tools/                dataset utilities, not part of the system under test
docs/                 grammar derivation, decision log, chapter drafts
```

## Modules and owners

`src/` holds all modules below. The commit history shows they were written with Claude; see README section 8 and `docs/contribution-log.md`.

| File | Does | Owner |
| --- | --- | --- |
| `grammar.py` | G = (V,T,P,S); load and print | A |
| `simplify.py` | ε, unit and useless-symbol elimination | A |
| `cnf.py` / `gnf.py` | normal forms + form verification | A |
| `dfa_min.py` / `nerode.py` | minimisation, distinguishability | A |
| `parser.py` | recursive descent + structured errors | B |
| `derivation.py` / `parse_tree.py` | derivations, parse tree | B |
| `ambiguity.py` / `viz.py` | polytomy ambiguity, display | B |
| `pda.py` / `cfg_to_pda.py` | automaton, simulation, construction | C |
| `cyk.py` / `pumping.py` | preservation checks, non-regularity | C |
| `regex_nfa.py` / `subset.py` | regex, Thompson, subset construction, automaton lexer | all |
| `turing.py` | Turing machine traversal, halting bound, RAM comparison | all |
| `mast.py` | two-tree MAST (DP + Hungarian), brute-force oracle | all |
| `main.py` | integrated pipeline | all |

## Running the tests

```bash
python -m tests.run_tests                      # all; missing modules SKIP
python -m tests.run_tests --category Invalid
python -m tests.run_tests --id TREE-V01
python -m tests.run_tests --record tests/test-record.csv --tester <name>
```

The runner expects `src/parser.py` to expose `parse(text)` or `is_valid(text)`,
and `src/grammar.py` to expose `load_grammar(path)`. Rename in the runner if
the group prefers other names.

Order of work: `grammar.py`, then `parser.py` (the critical path — every
progress-report screenshot comes from it), then derivations and parse tree,
then the PDA, then simplification, then CNF, then GNF.

## Known gaps

- `data/trees/real/` is empty. The requirements ask for 2–3 real-world Newick
  samples with a checked licence and an APA citation.
- Tables 3.1, 3.2 and 3.3 are referenced in the paper but not yet built.
- Comparison pairs: expected sizes are in `data/comparison-expected.csv`
  (rooted, hard polytomies); all twelve pass.

## Conventions

- British spelling in the paper (`minimise`, `recognise`), to match Chapters I
  and II.
- Commit messages say what changed and why. Git history is graded, and it is
  the evidence for the contribution log, so each member commits their own work.
