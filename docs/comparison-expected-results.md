# Comparison Pairs — Deriving Expected Results

Working notes for the 12 agreement-subtree pairs in `data/trees/comparison/`.

Your rules say every expected result is written from the formal specification
**before** the program runs, and that an expected answer is never changed
because the program disagreed. So this file is a method and a worksheet, not a
table of answers to copy. Two members deriving each pair independently and
comparing is the strongest way to fill it in.

---

## 1. Decide this first: rooted or unrooted

**Nothing in the specification says whether the comparison treats trees as
rooted or unrooted, and the answer changes most of the pairs.**

Take `COMP-09`:

```
A: (((A,B),C),(D,E));
B: (((A,B),D),(C,E));
```

Restrict both to the leaves `{A,B,D,E}`:

| | Induced tree |
| --- | --- |
| A | `((A,B),(D,E))` |
| B | `(((A,B),D),E)` |

**Unrooted:** a four-leaf unrooted tree has exactly one non-trivial split. Both
give `AB | DE`. They **agree**, so this subset counts and the agreement
subtree has at least 4 leaves.

**Rooted:** the root of A has children `{A,B}` and `{D,E}`. The root of B has
children `{A,B,D}` and `{E}`. Different shapes, so they **disagree** and this
subset does not count.

One decision, two different answers for the same pair.

### Which to choose

Newick files carry a root — `TREE-V08` is `(A:0.1,B:0.2)Root:0.0;` and your
grammar gives the outermost node a name slot. Taking the trees as **rooted** is
the reading that matches the format you are parsing, and rooted MAST is the
simpler algorithm to define and defend. The alternative is defensible too:
unrooted comparison is what most phylogenetics tools do, because an inferred
root is often arbitrary.

Pick one, record it in `decision-log.md`, state it in the Chapter 3
specification, and derive every expected result under it. The notes below
assume **rooted**.

---

## 2. The method

For a pair of trees T₁ and T₂:

1. **Take the common leaf set.** Leaves in only one tree can never be in an
   agreement subtree. If the trees share fewer than 3 leaves, stop — see the
   warning in section 4.
2. **Restrict each tree to a candidate subset L.** Delete every leaf not in L,
   then suppress internal nodes left with a single child.
3. **Compare the two restricted trees as rooted shapes**, ignoring branch
   lengths and internal labels.
4. **Work downward in size.** Start at the full common leaf set and remove one
   leaf at a time. The first size at which some subset agrees is the maximum.

A useful shortcut for step 3: two rooted trees on the same leaves are identical
exactly when they have the same set of clusters, where a cluster is the set of
leaves below one internal node.

**The maximum agreement subtree need not be unique.** `COMP-09` has at least
two of size 3 — `{A,B,C}` and `{A,B,D}` both give `((A,B),C)`-shaped trees. If
your engine returns one, say in the paper that it returns *a* maximum
agreement subtree, not *the* one, and record the size as the result rather
than the leaf set.

---

## 3. Worked example — COMP-09

```
A: (((A,B),C),(D,E));     clusters {A,B} {A,B,C} {D,E}
B: (((A,B),D),(C,E));     clusters {A,B} {A,B,D} {C,E}
```

Common leaf set `{A,B,C,D,E}`, five leaves.

**Size 5.** A has cluster `{A,B,C}`, B has `{A,B,D}`. These conflict — neither
is a subset of the other and they overlap. So the full set fails.

**Size 4.** Five subsets to check. Dropping `C` was worked through in section 1
and fails under the rooted reading. The other four fail similarly; `{A,C,D,E}`
gives `((A,C),(D,E))` against `((A,D),(C,E))`, which differ.

**Size 3.** `{A,B,C}` gives `((A,B),C)` from both trees. Agreement found.

**Expected result: 3 leaves.** Two distinct subsets achieve it.

---

## 4. A warning about COMP-07 and COMP-08

```
COMP-07   A: ((A,B),(C,D));   B: (A,B);      common leaves {A,B}
COMP-08   A: (A,B,C);         B: (B,C,D);    common leaves {B,C}
```

Both pairs share only **two** leaves, and *any* two trees agree on two leaves —
there is only one shape a two-leaf rooted tree can have. The expected answer is
2 in both cases, and it would still be 2 if you replaced the trees with
anything else sharing those leaves.

These two pairs therefore test that your engine **handles** a subset leaf set
and a partial overlap without crashing. They do not test whether it computes
the agreement correctly. That is worth saying plainly in Chapter 4 rather than
reporting two easy passes.

If you want them to carry real weight, enlarge the overlap — for example make
`COMP-08B` `(B,C,D,E)` against an `A` of `(A,B,C,E)`, giving three shared
leaves and a genuine comparison. Log the change if you make it.

---

## 5. Worksheet

Fill in by hand, under the rooted-or-unrooted decision you recorded. Derive
before running anything.

| Pair | What it tests | Common leaves | Expected MAST size | Derived by | Checked by |
| --- | --- | --- | --- | --- | --- |
| COMP-01 | Identical | | | | |
| COMP-02 | One swap | | | | |
| COMP-03 | Different arrangement | | | | |
| COMP-04 | Different leaf sets | | | | |
| COMP-05 | Differing resolution | | | | |
| COMP-06 | Same topology, different lengths | | | | |
| COMP-07 | Subset leaf set | 2 | 2 (trivial — see §4) | | |
| COMP-08 | Partial leaf overlap | 2 | 2 (trivial — see §4) | | |
| COMP-09 | Relocated subtree | 5 | 3 (worked in §3) | | |
| COMP-10 | No agreement, same leaves | 6 | | | |
| COMP-11 | Internal labels differ | 4 | | | |
| COMP-12 | Balanced vs caterpillar | 8 | | | |

Notes on the three largest:

- **COMP-10** is the pair that most needs two independent derivations. Its two
  trees conflict at every internal node, and checking all 6-, 5- and 4-leaf
  subsets by hand is laborious and easy to get wrong. Expect a small answer,
  but derive it rather than assuming one.
- **COMP-11** should come out at the full 4 leaves: the trees differ only in
  internal node labels, which the comparison ignores. It is a check that your
  engine compares topology and not labels.
- **COMP-12** is balanced against caterpillar on the same 8 leaves, so it is
  the realistic stress case — large enough that a brute-force search over
  subsets starts to cost something, which is worth timing.
