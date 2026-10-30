> **Working draft, superseded.** The submitted manuscript is the current text of
> Chapter III; its section 3.12 is the authoritative disclosure.

# CHAPTER III — METHODOLOGY

**Draft.** Sections 3.5 to 3.8 are deliberately left as headings: they are the
pseudocode for the transformation algorithms, and whoever writes each module
writes that section. Everything marked `[FILL]` is something only the group
knows.

Review every section before it goes into the paper. This draft describes what
the repository and your logged decisions say; where that differs from what the
group actually intends, the group is right.

---

## 3.1 Research and Development Approach

This project follows an **incremental development approach**, in which the
system is built as a sequence of working stages rather than designed completely
before implementation begins. Each stage produces a component that can be
executed and tested on its own, and each later stage depends on the output of
the one before it.

The approach was chosen because the components of the system stand in a strict
dependency order imposed by the theory itself. A context-free grammar must be
specified before it can be simplified; it must be simplified before it can be
converted to a normal form; and a pushdown automaton can only be constructed
from a grammar that already exists. Attempting these stages in parallel, or
specifying all of them before implementing any, would produce designs that
could not be validated until the end of the project.

Development proceeds in three increments:

1. **Preliminary increment.** Lexical analysis, finite automata, subset
   construction and regular expressions, establishing the token stream on which
   all later stages operate.
2. **Midterm increment.** Grammar specification, derivations and parse trees,
   grammar simplification, Chomsky and Greibach normal forms, pushdown automaton
   construction and simulation, and syntax analysis.
3. **Final increment.** Turing machine or RAM analysis, computational
   complexity, and the agreement-subtree comparison engine.

Each increment ends with the component executed against the test set described
in section 3.10, and with the corresponding section of this chapter written
while the implementation details are still current.

## 3.2 Project Requirements

### 3.2.1 Functional Requirements

The system shall:

1. Accept a Newick-format string as input and determine whether it belongs to
   the language defined by the project grammar.
2. Report a syntax error with its position, the token found, the token
   expected, and the production violated.
3. Represent a context-free grammar as G = (V, T, P, S), load one from a file,
   and display it.
4. Produce a leftmost and a rightmost derivation for an accepted string.
5. Construct and display the parse tree for an accepted string.
6. Demonstrate the ambiguity of the polytomy production by exhibiting two
   distinct parse trees for a single input, and demonstrate the right-recursive
   grammar that removes it.
7. Eliminate ε-productions, unit productions and useless symbols, reporting
   the grammar after each stage.
8. Convert a grammar to Chomsky Normal Form and to Greibach Normal Form, and
   verify that the result satisfies the defining conditions of each form.
9. Construct a pushdown automaton from a context-free grammar.
10. Simulate the pushdown automaton, displaying each instantaneous description
    as (state, remaining input, stack), and demonstrate acceptance by final
    state and by empty stack.
11. Minimise a deterministic finite automaton by partition refinement, and
    report which state pairs are distinguishable.
12. Demonstrate that the Newick language is not regular, by the pumping lemma.

### 3.2.2 Technical Requirements

1. The system is implemented in Python 3.11 or later.
2. The automata, grammar, and parsing algorithms are implemented directly. No
   third-party parsing, grammar or automata library is used for the core logic.
3. The system runs from a clean copy of the repository, with no dependence on
   private files or machine-specific paths.
4. All test data is held in the repository and catalogued in a manifest.
5. `[FILL — any requirement the instructor set that is not listed above]`

## 3.3 Formal Language and Grammar Specification

The system recognises a subset of the Newick format. The grammar is
G = (V, T, P, S) with start symbol `Tree`.

**Variables (V):** `Tree`, `Branch`, `Subtree`, `Internal`, `Leaf`,
`BranchSet`, `OptName`, `Length`

**Terminals (T):** `(` `)` `,` `:` `;` `name` `number`

`name` and `number` are token classes produced by the lexical analyser.
A `name` is one or more characters drawn from letters, digits, `_` and `-`.
A `number` is a sequence of digits optionally followed by a single `.` and
further digits; it is **unsigned**.

**Productions (P):**

```
Tree      -> Branch ;
Branch    -> Subtree Length
Subtree   -> Internal | Leaf
Internal  -> ( BranchSet ) OptName
Leaf      -> name
BranchSet -> Branch | Branch , BranchSet
OptName   -> name | ε
Length    -> : number | ε
```

### 3.3.1 Valid inputs

A string is valid when it consists of exactly one branch followed by a single
terminator. Within it: an internal node is a parenthesised list of one or more
children and may carry a name; a leaf is a name and **must** carry one; any
node may carry an unsigned decimal branch length; and nesting is unbounded
within the measured stack limit of section 3.10.

The requirement that a leaf carry a name is a group decision, recorded in the
decision log, taken because the alternative admits `(,)` and `()` as trees with
unnamed leaves rather than as the malformed inputs the project treats them as.

### 3.3.2 Invalid inputs

Six classes of malformed input are rejected, and the stage that rejects each
one differs:

| Class | Example | Rejected by |
| --- | --- | --- |
| Unbalanced parentheses | `(A,B` | Parser |
| Missing or misplaced terminator | `(A,B)` | Parser |
| Malformed branch length | `A:-1;` | Parser |
| Empty branch | `(A,,B);` | Parser |
| Trailing input | `A;B` | Parser |
| Character outside the alphabet | `A@;` | **Lexical analyser** |

The distinction in the final row matters: inputs containing a space inside a
label, `#`, `@`, a quoted label or a bracketed comment are rejected before the
parser is reached, because those characters are outside the alphabet and
produce no token.

### 3.3.3 Properties of the grammar

The grammar as given is **unambiguous**, because `BranchSet` is right-recursive.
The ambiguous form `BranchSet -> Branch | BranchSet , BranchSet` admits two
distinct parse trees for any node with three or more children, and section
`[FILL — the Chapter 4 section number]` exhibits both.

The grammar is **not LL(1)** as written: the two alternatives of `BranchSet`
share the prefix `Branch`, so one token of lookahead does not determine the
choice. `[FILL — state which fix the group used: left-factoring into
BranchSet -> Branch BranchSetTail, or an iterative loop on the comma — and why]`

`OptName` and `Length` are both nullable, so the ε-elimination stage of section
3.5 applies to the project grammar itself and not only to the demonstration
grammars.

## 3.4 System Architecture

The system is organised as a pipeline in which each stage consumes the output
of the previous one.

```
   Newick string
        |
        v
  [ Lexical analyser ]  --- rejects characters outside the alphabet
        |
        v  token stream
  [ Parser ]  <---- [ Grammar ]  <---- grammar file
        |                |
        |                +--> [ Simplification ] --> [ CNF ] --> [ GNF ]
        |                |
        |                +--> [ CFG-to-PDA ] --> [ PDA simulator ]
        v
  [ Parse tree ] --> [ Derivations ]
        |
        v
   Accept / structured error report
```

**Preliminary to Midterm.** The preliminary increment produced the lexical
analyser and the finite-automaton components. The Midterm increment adds the
grammar representation and everything downstream of it. The token stream is the
interface between the two: the preliminary components define it, and every
Midterm component consumes it.

`[FILL — redraw as a proper figure for the paper, and list the Prelim
corrections that changed the architecture]`

### 3.4.1 Module responsibilities

| Module | Input | Output | Responsibility |
| --- | --- | --- | --- |
| `grammar.py` | grammar file | G = (V, T, P, S) | Representation, loading, display |
| `parser.py` | token stream, grammar | parse tree or error | Recursive-descent syntax analysis |
| `derivation.py` | parse tree | derivation steps | Leftmost and rightmost derivations |
| `parse_tree.py` | parse tree | text rendering | Construction and display |
| `ambiguity.py` | ambiguous grammar | two parse trees | Polytomy ambiguity and its fix |
| `simplify.py` | grammar | grammar | ε, unit and useless-symbol elimination |
| `cnf.py` | grammar | grammar in CNF | Conversion and form verification |
| `gnf.py` | grammar | grammar in GNF | Conversion and form verification |
| `pda.py` | PDA, token stream | trace, accept/reject | Definition and stack simulation |
| `cfg_to_pda.py` | grammar | PDA | Standard construction |
| `cyk.py` | grammar in CNF, string | accept/reject | Language-preservation checking |
| `dfa_min.py` | DFA | minimal DFA | Partition refinement, distinguishability |
| `main.py` | — | — | Integrated pipeline |

## 3.5 Grammar Simplification

`[The member who implements simplify.py writes this section: the nullable-set
computation, the rewriting rule for ε-elimination, the unit-pair closure, and
the two-pass useless-symbol removal — non-generating first, then unreachable.
Give pseudocode for each, state the order the three stages run in and why that
order is required, and cite the textbook the algorithms come from.]`

## 3.6 Normal Forms

`[The member who implements cnf.py and gnf.py writes this section: the CNF
procedure for shortening long right sides and isolating terminals, the GNF
procedure, and the conditions each form checker verifies. Give pseudocode and
cite sources.]`

## 3.7 Pushdown Automaton Construction and Simulation

`[The member who implements pda.py and cfg_to_pda.py writes this section: the
formal definition of the PDA, the transition format, the stack operations, the
form of an instantaneous description, both acceptance conditions, and the
standard CFG-to-PDA construction. State whether the resulting automaton is
deterministic or non-deterministic, and justify the answer.]`

## 3.8 Syntax Analysis Procedure

`[The member who implements parser.py writes this section: how the token stream
is consumed, how each production maps to a function, how the LL(1) conflict in
BranchSet was resolved, and the structure of an error report — position, token
found, token expected, production violated.]`

## 3.9 Programming Environment

| Item | Value |
| --- | --- |
| Language | Python 3.11 or later |
| Libraries (core logic) | None — standard library only |
| Libraries (reporting) | `[FILL — e.g. matplotlib for performance charts, or "none"]` |
| Version control | Git, hosted on GitHub |
| Repository | `[FILL — repository URL]` |
| Editor | `[FILL]` |
| Operating system | `[FILL — the machines used for the timing runs in section 3.10]` |
| Testing | A test runner that reads the manifest and compares actual against expected results |

No parsing, grammar or automata library is used for the core logic. This is a
requirement of the project guidelines and also a methodological necessity: the
object of study is the algorithms themselves, so they must be visible in the
source.

## 3.10 Testing and Validation

### 3.10.1 Test categories

The test set holds `[FILL — current count]` catalogued items in
`data/manifest.csv`, one row per file recording its identifier, path, category,
what it tests, its expected result, and its source.

| Category | Count | Purpose |
| --- | --- | --- |
| Valid, normal | 10 | Baseline topologies and branch lengths |
| Valid, boundary | 5 | Single leaf, single child, 50 levels of nesting, a 255-character label, a 20-way polytomy |
| Invalid | 30 | Six error types, five variations each |
| Performance | 15 | Five sizes × three shapes, generated |
| Comparison | 24 | Twelve pairs for the agreement-subtree engine |
| Grammar | 27 | Valid and invalid definitions, ε, unit and useless-symbol demonstrations, ambiguity, normal-form checks, PDA cases, and two large generated grammars |
| Project grammar | 1 | The grammar of section 3.3 |
| Real-world | `[FILL]` | Samples trimmed to the supported subset |

### 3.10.2 How expected results are determined

Every expected result is derived from the formal specification **before** the
program is executed, and recorded in the manifest. An expected result is never
revised because the program disagreed with it: either the program is corrected,
or the reason the specification was wrong is recorded in the decision log.
Failed tests remain in the test record together with the correction applied.

Each test record carries: test identifier, requirement or objective, module
tested, formal model, input grammar or machine, input string or token stream,
expected output, actual output, pass or fail, tester, date, defect found,
corrective action, and retest result.

### 3.10.3 Regression testing

The full test set is re-run after each change to any module. Because the
expected results are held in the manifest rather than in the test code, a
change that alters behaviour is detected as a disagreement with the
specification rather than as a change in program output.

### 3.10.4 Language-preservation checking

The original, simplified, Chomsky and Greibach forms of a grammar must accept
the same language. This is checked by enumerating every token string up to a
chosen length over the seven token classes and confirming that all four
grammars agree on acceptance or rejection, using the CYK recogniser as a common
decision procedure.

`[FILL — the chosen length and the justification for it]`

**A finite set of tested strings is evidence of equivalence, not proof of it.**
The check can reveal a transformation that changes the language; it cannot
establish that none does. This limitation is stated here and repeated where the
results are reported.

### 3.10.5 Performance measurement

Recorded with every measurement: hardware, operating system, Python version,
input characteristics, unit of time (milliseconds), number of trials, and the
measurement method. `[FILL — number of trials; the requirements suggest 5 to 10,
reporting the median]`

Measured: grammar variables, terminals and productions before and after each
stage; ε-productions, unit productions and useless symbols removed; production
counts before and after CNF and GNF; derivation steps; parse-tree size; parsing
steps; maximum stack depth; pushdown automaton configurations; processing time;
memory use; and input length.

Unfavourable results are reported as measured. A fast execution does not
establish an asymptotic bound.

## 3.11 Development Procedure

The group followed these steps in order, each depending on the one before it:

1. Agreed the grammar on paper and recorded the decisions it rested on.
2. Corrected the preliminary modules and confirmed they run from a clean copy.
3. Built the parser, then the derivations, then the parse tree.
4. Built the pushdown automaton simulator, then the CFG-to-PDA construction.
5. Built grammar simplification, then Chomsky Normal Form, then Greibach Normal
   Form.
6. Completed DFA minimisation, distinguishability analysis, the Myhill–Nerode
   application, and the pumping-lemma proof.
7. Added structured error reporting and the CYK language-preservation checks.
8. Wrote the expected result for every test case, ran the suite, and recorded
   actual against expected.
9. Connected the modules into a single pipeline.
10. Recorded results, took evidence from the running program, and wrote
    Chapter IV.

The section of this chapter describing each module was written immediately
after that module was implemented, while the details were current.

`[FILL — adjust to the order actually followed, and add dates]`

## 3.12 Ethical and Responsible Development

**Citation.** Every algorithm, definition, figure and borrowed code fragment is
attributed in APA 7th edition format. The grammar simplification, normal-form
and pushdown-automaton algorithms are standard results and are cited to their
sources rather than presented as original work. `[FILL — the textbooks used]`

**Academic integrity.** No third-party library performs the automata, grammar
or parsing logic, and every member is able to explain the whole system and the
area assigned to them.

**Use of AI assistance.** `[FILL — this must be accurate and complete. As of
this draft, an AI assistant was used to: review the test dataset and identify
contradictions in it; derive the grammar in section 3.3 from the group's
existing test cases; set up the repository structure and documentation; and
draft sections of this chapter. The assistant also wrote the program's source
code, and its commits appear under its name in the repository history.
Update this list as the project proceeds, and confirm the disclosure format
your instructor requires.]`

**Code ownership.** Each area is assigned to one member, recorded in the
contribution log; the repository history shows the assistant's commits.

**Repository handling.** The repository holds no third-party data without a
checked licence and a citation. Test data taken from external sources is
recorded in the manifest with its origin.

**Reporting of results.** Results are reported as measured, including
unfavourable ones. Failed tests and the corrections applied to them remain in
the record.
