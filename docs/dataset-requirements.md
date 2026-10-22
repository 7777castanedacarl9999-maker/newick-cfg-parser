# Dataset Requirements (summary)

The full version is `Dataset_Requirements.docx` in the group's shared folder.
This copy records what the repository must contain, so the repo is complete on
its own.

## Counts

| Part | Midterm | Final | In repo now |
| --- | --- | --- | --- |
| Valid, normal trees | 10 | 10 | 10 |
| Valid, boundary trees | 5 | 5 | 5 |
| Invalid trees (6 error types × 5) | 30 | 30 | 30 |
| Real-world samples | 2–3 | 2–3 | **0 — still needed** |
| Grammar test files | ~25 | ~25 | 27 (25 + 2 large) |
| Performance trees (generated) | a few | 15 | 15 |
| Comparison pairs | — | 12 pairs (24 files) | 24 |

The project guidelines set no minimum number of test files. These counts are the
group's recommendation; confirm them with Mr. Urocay.

## Rules for every tree

- Supported alphabet only: letters, digits, `( ) , : ; . _ -`
- Valid trees may have unnamed internal nodes, optional non-negative decimal
  branch lengths, polytomies, and nesting up to the measured stack limit.
  Leaves must have a name.
- Each invalid tree breaks exactly one rule where possible, so each failure maps
  to one error type.
- Hand-written tests stay small enough to verify by hand.
- Real-world samples are trimmed to the supported subset (no quoted labels,
  comments or scientific notation) and the edit is recorded.

## Invalid tree error types

| Error type | Variations |
| --- | --- |
| Unbalanced parentheses | missing `)` at end; missing `)` in middle; extra `)`; missing `(`; `)(` |
| Missing terminator | no `;`; `;` in the wrong place; empty string; only `(A,B)`; doubled `;` |
| Malformed branch length | `A:x;` `A:;` `A:-1;` `A:1e-5;` `A:1.2.3;` |
| Empty branch | `(A,,B);` `(,A);` `(A,);` `(,);` `();` |
| Trailing input | `A;B` `(A,B);C;` `A;;` `A; X` `(A,B);)` |
| Invalid character | `A B;` `(A,B)#;` `A@;` a quoted label; a `[comment]` |

## Expected results

Written from the formal specification **before** the program runs. An expected
answer is never changed because the program disagreed — the program is fixed, or
the reason the specification was wrong is logged in `decision-log.md`. Failed
tests stay in the record.

A finite set of tested strings is supporting evidence, not proof of equivalence.
The paper must say so.

Grammar files follow the conventions in `grammar-file-format.md`, including the
reserved `eps` marker for the empty string.

## Where to get real Newick samples

Wikipedia ("Newick format"), Open Tree of Life, TreeBASE, NCBI Taxonomy,
TimeTree, and the test folders of Biopython, DendroPy, ETE Toolkit and the R
package ape. Check the licence before adding a file, and cite it in APA dataset
format:

> Author or Organization. (Year). *Title* (Version) [Data set]. Publisher.
