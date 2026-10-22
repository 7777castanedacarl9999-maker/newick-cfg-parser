# Newick CFG Parser

Design and Development of a Context-Free Grammar-Based Parser for Newick-Format
Phylogenetic Tree Validation and Comparison

**Course:** Automata and Compiler Theories and Formal Languages (CSP20253X)
**Group:** BSCS K31 — Castañeda, Pineda, Robles
**Language:** Python 3.11+

---

## 1. What this project does

The program decides whether a string in Newick format is a well-formed
phylogenetic tree, using a context-free grammar and a pushdown automaton rather
than a parsing library. It reports structured syntax errors, shows derivations
and parse trees, and applies the standard grammar transformations
(simplification, Chomsky Normal Form, Greibach Normal Form). The Final Term adds
an agreement-subtree comparison engine.

## 2. Requirements

- Python 3.11 or later
- No third-party packages are required for the core algorithms. The DFA, NFA,
  grammar, PDA and parsing logic are implemented directly in this repository, as
  the project guidelines require.

Optional packages used only for plotting or reporting belong in
`requirements.txt`, never in the core modules.

```bash
python --version        # expect 3.11 or later
pip install -r requirements.txt   # optional extras only
```

## 3. Repository layout

```
newick-cfg-parser/
├── README.md
├── requirements.txt
├── .gitignore
├── src/                  program modules (see section 5)
├── tests/                test runner and test records
├── data/
│   ├── manifest.csv      one row per test file
│   ├── grammars/         GRAM-*.txt
│   └── trees/
│       ├── valid/        TREE-V01 … TREE-V10
│       ├── boundary/     TREE-B01 … TREE-B05
│       ├── invalid/      TREE-I01 … TREE-I30
│       ├── real/         TREE-R01 … (real-world samples)
│       ├── generated/    TREE-G-*  (performance trees)
│       └── comparison/   COMP-01A/B … COMP-12A/B
├── docs/                 decision log, correction record, contribution log
└── results/              program output and timing runs (git-ignored)
```

## 4. How to run

Fill these in as each module lands. Every command must work from a clean clone
with no personal file paths.

```bash
# Validate one tree
python -m src.main --validate data/trees/valid/TREE-V01.nwk

# Show the leftmost derivation and parse tree
python -m src.main --derive data/trees/valid/TREE-V02.nwk

# Run the PDA simulator with a stack trace
python -m src.main --pda data/trees/valid/TREE-V01.nwk

# Print the grammar after each simplification stage
python -m src.main --simplify data/grammars/GRAM-V01.txt

# Run the full test suite against the manifest
python -m tests.run_tests
```

## 5. Modules

Written by the owner named in the master checklist. Each owner also writes that
module's Chapter 3 section and takes its screenshots.

| File | Does | Owner |
| --- | --- | --- |
| `src/grammar.py` | CFG representation G = (V, T, P, S); load and print | A |
| `src/dfa_min.py` | DFA minimization, distinguishability analysis | A |
| `src/nerode.py` | Myhill–Nerode equivalence classes | A |
| `src/simplify.py` | ε, unit and useless-symbol elimination | A |
| `src/cnf.py` | Chomsky Normal Form converter and form checker | A |
| `src/gnf.py` | Greibach Normal Form converter and form checker | A |
| `src/derivation.py` | Leftmost and rightmost derivations | B |
| `src/parse_tree.py` | Parse-tree construction and display | B |
| `src/ambiguity.py` | Polytomy ambiguity demo, right-recursive fix | B |
| `src/parser.py` | Recursive-descent parser, structured error reporting | B |
| `src/viz.py` | Parse tree and state diagram output | B |
| `src/pda.py` | PDA definition, stack simulator, acceptance conditions | C |
| `src/cfg_to_pda.py` | Automatic CFG-to-PDA conversion | C |
| `src/cyk.py` | CYK recognizer for language-preservation checks | C |
| `src/pumping.py` | Pumping-lemma proof and decomposition demo | C |
| `src/main.py` | Integrated pipeline | All |

No stub files are committed for these. Each owner creates their own file when
they write it, so the git history shows who wrote what — which the contribution
log and checklist item 31 both depend on.

## 6. Dataset

`data/manifest.csv` has one row per test file: ID, file, category, what it
tests, expected result, source. The expected result is written from the formal
specification **before** the program runs.

Grammar files follow `docs/grammar-file-format.md`, which declares the reserved
`eps` empty-string marker and the rule for undefined variables. Both are group
decisions recorded in `docs/decision-log.md` and still need the instructor's
confirmation.

Two utilities keep the dataset honest:

```bash
python tools/organize_dataset.py --source data --dry-run   # every manifest row has its file
python tools/generate_large_grammars.py                    # regenerate GRAM-L01 and GRAM-L02
``` An expected answer is never changed
because the program disagreed; the program is fixed, or the reason the
specification was wrong is logged.

Counts by category are in `docs/dataset-requirements.md`.

## 7. Reproducibility

From a clean clone, the commands in section 4 must load the sample files, run
every module and the tests, and reproduce the expected outputs. Nothing may
depend on private files or personal file paths. Generated performance trees use
a fixed random seed, and the generator script is in the repository.

## 8. Academic integrity

Every algorithm, definition, figure and borrowed code fragment is acknowledged
in the paper using APA 7th edition. AI assistance is disclosed as the course
requires. The core automata and parsing algorithms are the group's own work.
