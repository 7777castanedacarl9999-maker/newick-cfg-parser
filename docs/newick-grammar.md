# The Newick Grammar

The formal specification the parser, the PDA and every transformation stage
work from. The productions live in `data/grammars/newick.txt`; this file
records where each one comes from, so section 3.3 of the paper can cite the
evidence rather than assert the rules.

**Verify this before you build on it.** Step through all 45 hand-written trees
and confirm each derives or fails as the manifest says. Section 5 below has the
table. A grammar you have checked yourself is one you can defend; one you took
on trust is not.

---

## 1. The grammar

G = (V, T, P, S)

**S** = `Tree`

**V** = { `Tree`, `Branch`, `Subtree`, `Internal`, `Leaf`, `BranchSet`,
`OptName`, `Length` }

**T** = { `(`, `)`, `,`, `:`, `;`, `name`, `number` }

**P**:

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

Terminals are written lowercase because `grammar-file-format.md` reads an
uppercase initial as a variable. `name` and `number` are token classes the
lexer produces, not literal text.

### The two lexical classes

| Token | Matches | Does **not** match |
| --- | --- | --- |
| `name` | one or more of letter, digit, `_`, `-` | a run containing a space or any character outside the alphabet |
| `number` | digits, optionally one `.` then digits | a leading `-`, an exponent, a second `.` |

`number` is **unsigned**, which is what rejects `TREE-I13` (`A:-1`). The `-`
character stays in the alphabet because names may contain it.

---

## 2. Where each production comes from

| Production | Forced by | Which shows |
| --- | --- | --- |
| `Tree -> Branch ;` | `I06`–`I10`, `I21`–`I25` | Exactly one terminator, at the end, nothing after it |
| `Branch -> Subtree Length` | `V01`, `V03`, `V08` | A length is optional, and may sit on the outermost node |
| `Subtree -> Internal \| Leaf` | `V01` vs `V02` | A bare name is a whole tree; so is a parenthesised group |
| `Internal -> ( BranchSet ) OptName` | `V02`, `V06` | The name of an internal node follows the closing paren |
| `Leaf -> name` | `V01`, `B01`, and the decision log | Leaves must be named — no ε alternative here |
| `BranchSet -> Branch \| Branch , BranchSet` | `B02`, `V04`, `B05`, `I16`–`I20` | One or more children, no empty element |
| `OptName -> name \| eps` | `V02` vs `V06` | Internal nodes may be unnamed |
| `Length -> : number \| eps` | `V03` vs `V02`, `I11`–`I15` | Optional, and tightly shaped when present |

The three deepest trees — `V07`, `V09`, `B03` — add no production. Recursion
through `Subtree -> Internal` already covers them. In the paper they are
regression cases, not specification cases, and saying so shows you know the
difference.

---

## 3. Two decisions baked in

Both belong in `decision-log.md`, and both are reversible.

**ε-productions rather than doubled alternatives.** `OptName` and `Length`
could each have been written as two alternatives on their parent instead
(`Internal -> ( BranchSet ) name | ( BranchSet )`). Using `eps` keeps the rules
short and, usefully, means your own grammar has two nullable variables — so
the ε-elimination stage has real work to do on the project grammar, not only on
the `GRAM-E*` fixtures. That is a better Chapter 4 result.

**`BranchSet` is right-recursive, so this grammar is unambiguous.** That is
deliberate, and it is the *fixed* form. For checklist item 11 you need the
ambiguous form as well:

```
BranchSet -> Branch | BranchSet , BranchSet        ambiguous
```

With that version, `(A,B,C);` has two distinct parse trees — group the first
two children or the last two. That is the polytomy ambiguity your `GRAM-A01`
demonstrates and `GRAM-A02` fixes. Show both parse trees, then show the
right-recursive version above, and explain that it forces one grouping.

---

## 4. One thing to handle before you write the parser

`BranchSet -> Branch | Branch , BranchSet` has a **common prefix**: both
alternatives start with `Branch`. A recursive-descent parser cannot choose
between them by looking at one token, so this grammar is not LL(1) as written.

Two standard fixes, and you should pick one knowingly:

```
left-factored:
BranchSet     -> Branch BranchSetTail
BranchSetTail -> , BranchSet | eps
```

or parse one `Branch`, then loop while the next token is a comma. The loop is
easier to read; the left-factored grammar is easier to *prove* LL(1), and it
keeps the code and the paper's grammar in one-to-one correspondence.

Whichever you choose, say so in section 3.8 and explain why — "this grammar
needed left-factoring before recursive descent, and here is why" is a strong
thing to be able to answer when asked.

---

## 5. Verification worksheet

Fill this in yourselves. Derive by hand; do not run anything yet.

| Tree | Input | Expected | Derives? | Checked by |
| --- | --- | --- | --- | --- |
| `V01` | `A;` | Accept | | |
| `V02` | `(A,B);` | Accept | | |
| `V03` | `(A:0.1,B:0.2);` | Accept | | |
| `V04` | `(A,B,C);` | Accept | | |
| `V05` | `((A,B),C);` | Accept | | |
| `V06` | `(A,B)F;` | Accept | | |
| `V07` | `(((A,B),C),D);` | Accept | | |
| `V08` | `(A:0.1,B:0.2)Root:0.0;` | Accept | | |
| `V09` | `(A,B,(C,D));` | Accept | | |
| `V10` | `((A:1.5,B:2.5)Node1:0.5,C:3.0)Root;` | Accept | | |
| `B01` | `LeafNode;` | Accept | | |
| `B02` | `(A);` | Accept | | |
| `B03` | 50 levels | Accept | | |
| `B04` | 255-char name | Accept | | |
| `B05` | 20 children | Accept | | |
| `I01`–`I30` | see manifest | Reject | | |

The four most likely to expose a mistake:

- **`B02`** `(A);` — does `BranchSet` really accept a single `Branch`?
- **`V08`** — does a `Length` reach the outermost node? Trace it through
  `Tree -> Branch ;` and `Branch -> Subtree Length`.
- **`I20`** `();` — `BranchSet` has no ε alternative, so this must fail. Check
  that you did not give it one.
- **`I14`** `A:1e-5;` — this fails in the **lexer**, not here. `1` scans as
  `number`, then `e-5` scans as `name`, and no production allows a `name` after
  a `number`. Be ready to say which stage rejects it.

---

## 6. Where this goes in the paper

Section 3.3 wants G = (V, T, P, S) written out, plus a statement of which
inputs are valid and which are not. Section 1 above is that, and section 2 is
the justification that turns an assertion into a derivation. Cite the test IDs
in the paper the same way this file does — it is what shows the grammar was
designed against a specification rather than fitted to whatever the program
happened to accept.
