# Decision Log

Every change to the grammar, the supported subset, the algorithms or the scope
goes here. The guidelines require that the title, problem, language class and
algorithms are not changed without instructor approval, and an approved change
needs an entry below.

| Date | Decision | Reason | Approved by | Affects |
| --- | --- | --- | --- | --- |
| 2026-09-?? | Leaves must have a name | Removes an ambiguity in the Leaf rule | — | `grammar.py`, all invalid trees of the empty-branch type |
|  |  |  |  |  |

## Entry format

For anything larger than a one-line change, write it out:

### YYYY-MM-DD — short title

**What changed.** The rule, module or scope item, before and after.

**Why.** The problem it fixes, with the test or example that exposed it.

**Approved by.** Instructor, or "group decision" for anything inside the
approved scope.

**Consequences.** Files, tests and paper sections that must be updated.
