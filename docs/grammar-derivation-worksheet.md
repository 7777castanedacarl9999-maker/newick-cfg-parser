# Deriving the Newick Grammar from the Test Set

A working session for recovering the formal grammar. The result goes in
`data/grammars/newick.txt` and becomes section 3.3 of the paper, so write it
yourselves — you each have to explain it at the defense.

The good news: your 45 hand-written trees already pin down nearly every
production. Each valid tree is a string the grammar **must** derive; each
invalid tree is one it **must not**. That is a specification, just written as
examples instead of rules. The work is turning it back into rules.

---

## Step 1 — The terminals

The Dataset Requirements fix the alphabet: letters, digits, and
`( ) , : ; . _ -`. Grouping those into token classes gives:

| Token | Matches |
| --- | --- |
| `LPAREN` | `(` |
| `RPAREN` | `)` |
| `COMMA` | `,` |
| `COLON` | `:` |
| `SEMI` | `;` |
| `NAME` | a run of letters, digits, `_`, `-` |
| `NUMBER` | an unsigned decimal |

**Seven token classes** — which is exactly the number your language-preservation
test assumes when it says 7 token types give about 2 million strings at length
8. That the two agree is a good sign the subset is the one you meant.

Where the boundary runs between `NAME` and `NUMBER` matters: `-` is in the
alphabet and may appear inside a name, but `TREE-I13` (`A:-1`) must be
rejected. So a branch length is an **unsigned** decimal, and the `-` is not
part of `NUMBER`.

---

## Step 2 — Read the constraints off the valid trees

Each of these forces something. Work left to right and ask what rule the
previous trees did not already give you.

| Tree | Content | Forces |
| --- | --- | --- |
| `V01` | `A;` | A bare leaf, with no parentheses, is a whole tree |
| `V02` | `(A,B);` | An internal node; it may be unnamed |
| `V03` | `(A:0.1,B:0.2);` | A branch length may follow a child |
| `V04` | `(A,B,C);` | Polytomy — a node takes **any** number of children, not two |
| `V05` | `((A,B),C);` | A child may itself be an internal node |
| `V06` | `(A,B)F;` | An internal node may carry a name, written after `)` |
| `V08` | `(A:0.1,B:0.2)Root:0.0;` | The outermost node may carry a name **and** a length |
| `V10` | `((A:1.5,B:2.5)Node1:0.5,C:3.0)Root;` | Name and length together on an inner node too |
| `B01` | `LeafNode;` | A name is a run of characters, not one letter |
| `B02` | `(A);` | **One** child is enough |
| `B05` | 20 children | No upper bound on children |

`V07`, `V09` and `B03` add nesting depth but no new rule — recursion already
covers them. Worth noting in the paper: they are regression cases, not
specification cases.

---

## Step 3 — Read the prohibitions off the invalid trees

These are the ones that stop the grammar being too permissive. Group them by
which rule has to do the rejecting, because that tells you where each rule's
edges must be tight.

| Trees | Content | The rule that must reject it |
| --- | --- | --- |
| `I16`–`I20` | `(A,,B)` `(,A)` `(A,)` `(,)` `()` | The child list: no empty element, and **at least one** child |
| `I11`–`I15` | `A:x` `A:` `A:-1` `A:1e-5` `A:1.2.3` | The length rule: digits required, unsigned, no exponent, at most one `.` |
| `I06`–`I10` | missing, misplaced, doubled `;` | The top rule: exactly one terminator, at the end |
| `I21`–`I25` | `A;B` `(A,B);C;` `A;;` `A; X` `(A,B);)` | The top rule again: nothing after the terminator |
| `I01`–`I05` | unbalanced or inverted parens | Falls out of the recursion — no extra rule needed |
| `I26`–`I30` | `A B;` `#` `@` quoted label `[comment]` | The **lexer**, not the grammar — these characters are outside the alphabet |

That last row matters for Chapter 3. Five of your thirty invalid trees are
rejected before the parser ever runs. Say which stage rejects what; it is
exactly the kind of distinction the Q&A rubric probes.

---

## Step 4 — Write the productions

Start at the top. The outermost structure is the one rule the prohibitions
above constrain most tightly:

```
Tree -> Branch SEMI
```

One branch, one terminator, nothing after — which is what kills `I06` through
`I10` and `I21` through `I25` in a single rule.

Now work downward. Each of these needs one production, and the evidence for
each is in the tables above:

1. **`Branch`** — a subtree, optionally followed by a length.
   *Evidence:* `V01` (no length), `V03` (length), `V08` (length on the root).
2. **`Subtree`** — either a leaf or an internal node.
   *Evidence:* `V01` versus `V02`.
3. **`Leaf`** — a name. *Nothing else*, by your logged decision that leaves must
   be named. *Evidence:* `V01`, `B01`; and `I17`–`I19`, which this rule plus
   the child-list rule must jointly reject.
4. **`Internal`** — `(`, a child list, `)`, then an optional name.
   *Evidence:* `V02` (unnamed), `V06` (named), `V10` (named, with a length
   coming from `Branch` above it).
5. **`BranchSet`** — one or more branches separated by commas.
   *Evidence:* `B02` (one), `V02` (two), `B05` (twenty); and `I16`–`I20`, which
   force "one or more" rather than "zero or more", and forbid an empty element
   between commas.
6. **`Length`** — `:` followed by an unsigned decimal.
   *Evidence:* `I11`–`I15` define its exact shape.

Two of these need a decision about **how** you write "optional" and "one or
more", because it affects everything downstream:

- An ε-production (`OptName -> NAME | eps`) is the direct way, and your
  ε-elimination stage then has real work to do on your own grammar, which is
  nice for Chapter 4.
- Two alternatives instead (`Internal -> ( BranchSet ) NAME | ( BranchSet )`)
  avoids ε but doubles some rules.

Pick one and note it in `decision-log.md`.

**`BranchSet` is where your ambiguity analysis lives.** Written as
`BranchSet -> Branch | BranchSet , BranchSet`, a three-child polytomy has two
parse trees — that is the ambiguity your `GRAM-A01` demonstrates, and
`GRAM-A02` is the right-recursive fix. Write the ambiguous form first so you
can show both parse trees, then show the fix. Checklist item 11 wants exactly
that.

---

## Step 5 — Check it before you write any code

For each of the 45 hand-written trees, derive by hand whether your grammar
accepts it, and compare against the manifest's expected result. Every
disagreement is either a missing rule or a rule that is too loose — fix the
grammar, not the expectation.

The ones most likely to catch an error: `B02` (does your child list really
allow one?), `V08` (does a length reach the outermost node?), `I20` (does `()`
fail, or does your child list quietly allow empty?).

When it agrees on all 45, save it as `data/grammars/newick.txt`, add a manifest
row, and paste it into section 3.3 with the terminal set, the variable set, the
productions, and the start symbol written out as G = (V, T, P, S).
