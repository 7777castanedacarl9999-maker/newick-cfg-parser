# Group Contribution Log

Who did what, with dates. Each entry cites its evidence: the commit history,
the Midterm manuscript, or the Midterm defense video.

**Group:** BSCS K31 — Castañeda, Pineda, Robles

## How the source code was produced

The source code (`src/`, `tests/`, `tools/`) was written with Claude, an AI
assistant made by Anthropic, and committed under the author name "Claude".
The manuscript discloses this in section 3.12. Members are credited below only
for work the record shows.

## Record

| Date | Member | Work | Evidence |
| --- | --- | --- | --- |
| 2026-10-22 | Claude (AI) | Repository scaffold, dataset manifest, document templates | commit `32d3f0a` |
| 2026-10-22 | Castañeda | Uploaded the test files (trees and grammars) | commits `17dd30b`, `62991e3`, `1580727` (account QuinCm) |
| 2026-10-22 | Claude (AI) | Dataset corrections, the Newick grammar and its derivation, test runner, Chapter 3 draft | commits `a26cdc9` to `cd514c0` |
| 2026-10-22 to 10-23 | Claude (AI) | All program modules: grammar, lexer, parser, simplification, CNF, GNF, PDA, CYK, derivations, ambiguity, pumping lemma, DFA minimisation, Myhill–Nerode, parse tree, pipeline | commits `88043ac` to `f5ca95f` |
| by 2026-10-30 | Castañeda | Ran the program for the Chapter IV timings (Lenovo IdeaPad Slim 3, Windows 11, Python 3.14.5) | manuscript section 4.3.4 |
| by 2026-10-30 | Castañeda | Presented the introduction, objectives, problem, scope, non-regularity, limitations and conclusions | defense video, slides 1–5 and 15 |
| by 2026-10-30 | Pineda | Presented the grammar, ambiguity and derivations, simplification and normal forms, the pushdown automaton, and DFA minimisation | defense video, slides 6–10 |
| by 2026-10-30 | Robles | Presented the system design, implementation approach, testing and performance | defense video, slides 11–14 and 16 |
| 2026-10-30 | Castañeda | Removed the README placeholder | commit `a20984d` |

## Assigned areas

As stated in the defense video (slide 15). Each member answers for one area
at the defense and must still be able to explain every module.

| Member | Area |
| --- | --- |
| Castañeda | Grammar transformations (simplification, CNF, GNF), DFA minimisation, Myhill–Nerode |
| Pineda | Parser, derivations, ambiguity analysis |
| Robles | Pushdown automaton, non-regularity (pumping lemma), test suite |

## Final-term assignments (manuscript section 4.5)

| Member | Task |
| --- | --- |
| All | Add the Preliminary-term NFA, subset-construction and regular-expression modules and confirm they run from a clean copy |
| Robles | Collect two to three real-world Newick samples, each with a checked licence and an APA citation |
| Robles | Derive by hand the expected results for the twelve comparison pairs |
| Castañeda | Ask the instructor whether closure properties are required and whether a minimum test count applies |
| Pineda | Add graphical state diagrams if time allows |
| All | Agreement-subtree comparison engine, Turing machine or RAM analysis, complexity analysis |
