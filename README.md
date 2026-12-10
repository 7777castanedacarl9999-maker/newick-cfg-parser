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
an agreement-subtree comparison engine, a Turing-machine traversal with its
halting bound, the regular-expression to NFA to DFA pipeline that builds the
lexer, and measured complexity results.

**Pipeline at a glance**

```
token regexes --Thompson--> eps-NFA --subset construction--> DFA --minimise--> lexer DFA
Newick text --lexer--> tokens --recursive descent (= PDA)--> parse tree
parse tree --Turing machine--> post-order traversal (halts in < (n+2)^2 steps)
two parse trees --Steel-Warnow DP + Hungarian matching--> maximum agreement subtree
```

## 2. Requirements

- Python 3.11 or later
- Optional: [Graphviz](https://graphviz.org/download/) (`dot` on the PATH) to turn
  the `--viz` diagrams into PNG images. Without it the `.dot` files are still written.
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
│       ├── real/         real-world samples (empty at the Midterm; planned for the Final)
│       ├── generated/    TREE-G-*  (performance trees)
│       └── comparison/   COMP-01A/B … COMP-12A/B
├── docs/                 decision log, correction record, contribution log
└── results/
    └── final/            committed Final-term evidence: test output, benchmark CSVs,
                          and the captured output of every demonstration command (runs/)
```

## 4. How to run

Run every command from the `newick-cfg-parser` folder. Each one works from a
clean clone, with no personal file paths. Bracketed arguments are optional.

```bash
# Lexing and parsing
python -m src.main --validate   data/trees/valid/TREE-V01.nwk     # accept or reject, with a structured error
python -m src.main --tree       data/trees/valid/TREE-V10.nwk     # parse tree and its measurements
python -m src.main --derive     data/trees/valid/TREE-V02.nwk     # leftmost derivation
python -m src.main --derive     data/trees/valid/TREE-V02.nwk --rightmost

# Grammar and its transformations (default: data/grammars/newick.txt)
python -m src.main --grammar    [grammar file]                    # G = (V, T, P, S)
python -m src.main --simplify   [grammar file]                    # after each simplification stage
python -m src.main --cnf        [grammar file]                    # Chomsky Normal Form, with form check
python -m src.main --gnf        [grammar file]                    # Greibach Normal Form, with form check
python -m src.main --ambiguity  [children]                        # polytomy ambiguity (default 3)

# Automata
python -m src.main --pda        data/trees/valid/TREE-V02.nwk     # PDA from the grammar, stack trace
python -m src.main --dfa        [number|name]                     # DFA minimisation
python -m src.main --nerode     [number|name]                     # Myhill-Nerode classes
python -m src.main --pumping    [p]                               # pumping-lemma argument

# Whole pipeline, and checks
python -m src.main --all        data/trees/valid/TREE-V03.nwk     # every stage that takes a tree
python -m src.main --preserve   [max length]                      # original, simplified, CNF, GNF agree (default 5; the paper uses 8)

# Final term
python -m src.main --regex      "[0-9]+(\.[0-9]+)?"             # regex -> eps-NFA -> DFA -> minimal DFA
python -m src.main --lexdfa     data/trees/valid/TREE-V03.nwk     # automaton-built lexer vs hand lexer
python -m src.main --turing     data/trees/comparison/COMP-09A.nwk  # Turing-machine post-order traversal
python -m src.main --compare    data/trees/comparison/COMP-09A.nwk data/trees/comparison/COMP-09B.nwk
python -m src.main --compare    A.nwk B.nwk C.nwk                 # three trees: exhaustive (NP-hard case)
python -m src.main --final      data/trees/comparison/COMP-12A.nwk data/trees/comparison/COMP-12B.nwk
python -m src.main --closure                                      # closure of CFLs under union, concatenation, star
python -m src.main --reduction                                    # worked NP-hardness reduction, checked on 200 random graphs
python -m src.main --viz                                          # state diagrams and trees as .dot (and .png with Graphviz)

python -m tests.run_tests                                         # 112 catalogued tests + 57 Final-term checks
python tools/benchmark.py                                         # timings in results/final/ (about 30 s)
```

On Windows use `py` in place of `python3`/`python` if that is how Python is
installed. Every command above was run from a clean clone to produce the files
in `results/final/`.

To check your own tree, save it as a `.nwk` file in this folder and pass its
name, for example `python -m src.main --validate my-tree.nwk`.

## 5. Modules

| File | Does |
| --- | --- |
| `src/lexer.py` | Lexical analysis: characters to positioned tokens, lexical errors |
| `src/parser.py` | Recursive-descent parser over the left-factored grammar, structured errors |
| `src/grammar.py` | CFG representation G = (V, T, P, S); load and print |
| `src/derivation.py` | Leftmost and rightmost derivations |
| `src/parse_tree.py` | Parse-tree construction, display and measurements |
| `src/ambiguity.py` | Polytomy ambiguity demonstration and the right-recursive fix |
| `src/simplify.py` | ε, unit and useless-symbol elimination |
| `src/cnf.py` | Chomsky Normal Form converter and form checker |
| `src/gnf.py` | Greibach Normal Form converter and form checker |
| `src/cfg_to_pda.py` | Automatic CFG-to-PDA construction |
| `src/pda.py` | PDA definition, stack simulation, acceptance by empty stack and final state |
| `src/cyk.py` | CYK recogniser for the language-preservation check |
| `src/dfa_min.py` | DFA minimisation and distinguishability |
| `src/nerode.py` | Myhill–Nerode equivalence classes |
| `src/pumping.py` | Pumping-lemma argument for non-regularity |
| `src/regex_nfa.py` | Regular-expression parser and Thompson's construction (eps-NFA) |
| `src/subset.py` | Subset construction, the automaton-built lexer, NFA/DFA equivalence check |
| `src/turing.py` | Turing-machine simulator, post-order traversal machine, RAM comparison |
| `src/mast.py` | Two-tree maximum agreement subtree (Steel-Warnow DP, Hungarian matching), brute-force oracle |
| `src/closure.py` | Closure constructions (union, concatenation, Kleene star) checked with CYK |
| `src/reduction.py` | Worked reduction INDEPENDENT-SET to k-tree MAST, checked on random graphs |
| `src/viz.py` | Graphviz state diagrams (lexer DFA, NFA, PDA, TM) and tree drawings |
| `src/main.py` | Integrated pipeline: one entry point over every stage |

`tools/benchmark.py` runs the four performance experiments of Chapter IV.

The member who answers for each area is listed in section 8.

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
```

An expected answer is never changed
because the program disagreed; the program is fixed, or the reason the
specification was wrong is logged.

Counts by category are in `docs/dataset-requirements.md`.

`data/comparison-expected.csv` holds the expected agreement-subtree size for
each of the twelve comparison pairs, derived by hand from the rooted-tree
specification before the comparison engine was written.

## 7. Reproducibility

From a clean clone, the commands in section 4 must load the sample files, run
every module and the tests, and reproduce the expected outputs. Nothing may
depend on private files or personal file paths. Generated performance trees use
a fixed random seed, and the generator script is in the repository.

## 8. Academic integrity

Every algorithm, definition, figure and borrowed code fragment is acknowledged
in the paper using APA 7th edition. No third-party library performs any part of
the automata, grammar or parsing logic.

Each member is responsible for explaining the whole system and an assigned
area:

| Member | Assigned area |
| --- | --- |
| Castañeda | Grammar transformations (simplification, CNF, GNF), DFA minimisation, Myhill–Nerode |
| Pineda | Parser, derivations, ambiguity analysis |
| Robles | Pushdown automaton, non-regularity (pumping lemma), test suite |

Dated contributions are in `docs/contribution-log.md`.
