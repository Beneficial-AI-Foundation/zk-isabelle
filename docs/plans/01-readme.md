# Item 1: README, status table and docs layout

Source: [docs/ROADMAP.md](../ROADMAP.md), item 1, decided with Jin on
2026-11-20:

- Archive `docs/PLAN.md` in `docs/archive/`.
- Keep documentation in `docs/` where possible; `README.md` and
  `CLAUDE.md` stay at the root.
- Update the README first, with a status table that shows which stage we
  are in and the progress made.

Repo: `Beneficial-AI-Foundation/zk-isabelle` (private), branch
`item-01-readme` off `main` at the commit that added `docs/ROADMAP.md`
and this plan. Under the standing
authorization for this repository, the branch is merged into `main` by
fast-forward and pushed once every gate passes.

## Facts checked (`main` at 3808971, 2026-11-20)

- `docs/PLAN.md` (93 lines) contains only external links, so it can move
  one directory down without breaking any of them.
- 11 references to `docs/PLAN.md` in 5 files: `CLAUDE.md` (4: lines 3,
  37, 43, 56), `README.md` (3: lines 73, 84, 102), `examples/README.md`
  (2: lines 8, 53), `examples/export-pure.sh` (1: line 40, a comment),
  `isabelle/README.md` (1: line 4). Nothing under `docs/walkthrough/`
  refers to it.
- The published walkthrough page links to GitHub permalinks pinned to
  3808971, so the move does not break it and it is not regenerated.
- `zk/README.md` and `lean/README.md` label sections "step 3" to "step 7".
  These name the steps of the first slice and stay valid.
- Theory counts for the status table, from the import closure of
  `src/HOL/Nat.thy` and `src/HOL/Main.thy` in Isabelle2025: 13 and 95.
- `docs/ROADMAP.md` and this plan were committed to `main` before this
  item starts. Until change 1, the roadmap's link to `archive/PLAN.md`
  points to a file that does not exist yet.

## Scope

Changes:

1. `git mv docs/PLAN.md docs/archive/PLAN.md`, with one line added under
   its title: archived on 2026-11-20 when the first slice was done; the
   current plan is [../ROADMAP.md](../ROADMAP.md).
2. Point the 11 references at `docs/archive/PLAN.md`; in `CLAUDE.md` they
   are rewritten as described below.
3. None: `docs/ROADMAP.md` and this file are already on `main`.
4. Rewrite `README.md` (outline below).
5. Edit `CLAUDE.md` (below).
6. Tick item 1 in `docs/ROADMAP.md`.
7. Create the annotated tag `s0-first-slice` on 3808971, the last commit
   of the first slice (the commit the walkthrough page pins), with the
   message "First slice: Pure lemma to Lean axiom via a RISC Zero
   receipt", and push it. The demo itself stays where it is (decided with
   Jin on 2026-11-20; see the S0 section of the roadmap).

Out of scope: `docs/EMBEDDING_DECISIONS.md` (item 2); version changes
(item 3); CI (item 4); `manifest.json` and a generated status table (items
7 and 10); regenerating the walkthrough page; the "step N" labels in
`zk/README.md` and `lean/README.md`. No code, script behaviour, Lean file,
receipt or policy changes.

## Commits

1. **Archive the first-slice plan.** Changes 1 and 2 (path-only edits
   in `README.md` and `CLAUDE.md`).
2. **Rewrite the README with a status table.** Changes 4, 5, 6.

Each commit leaves every link valid. Change 7 is a tag, not a commit; it
can be pushed at any point.

## README outline

1. **Title and one line.** Unchanged: zero-knowledge proofs that an
   Isabelle proof type-checks, so that Lean can use the theorem without
   re-checking the proof.
2. **Goal.** One paragraph: every theory of the seL4 proofs (l4v) in Lean,
   each Isabelle theorem a Lean axiom backed by a receipt; the first slice
   (one Pure lemma) is done; the stages and work items are in
   `docs/ROADMAP.md`, as a link.
3. **Status.** A "Now" line naming the current item of each active lane,
   with links into the roadmap (after this item: "Now: item 2,
   `docs/EMBEDDING_DECISIONS.md` skeleton"; once S1 starts, for example
   "Now: translation lane item 9; proving lane item 15"). Then the table:

   | Stage | Scope | Items done | Theories translated | Checked | Receipt |
   | --- | --- | --- | --- | --- | --- |
   | S0 | Pure demo | 1 of 4 | 1 of 1 | 1 of 1 | 1 of 1 |
   | S1 | HOL up to `Nat` | 0 of 14 | 0 of 13 | 0 of 13 | 0 of 13 |
   | S2 | HOL `Main` | 0 of 4 | 0 of 82 | 0 of 82 | 0 of 82 |
   | S3 | `Word_Lib` | 0 of 3 | counted at S2 review | | |
   | S4 | l4v `Lib`, `Monads` | 0 of 3 | counted at S3 review | | |
   | S5 | seL4 RISCV64 specifications | 0 of 5 | counted at S4 review | | |
   | S6 | seL4 RISCV64 proofs | 0 of 2 | counted at S5 review | | |

   Item counts come from `docs/ROADMAP.md` (S0 items 1 to 4, S1 5 to 18,
   S2 19 to 22, S3 23 to 25, S4 26 to 28, S5 29 to 33, S6 34 and 35). The
   S0 theory is `ZK_Demo.Demo`, whose named theorem `imp_distrib` is the
   one Lean axiom. Two sentences under the table: "Theories translated"
   is the translation lane's progress, "Checked" and "Receipt" the proving
   lane's (statuses as in the roadmap); the table is updated by hand until
   `manifest.json` exists (item 10).
4. **Walkthrough page.** The existing paragraph, unchanged.
5. **Idea**, **Flow** (the Mermaid diagram and the table) and **What has
   to be trusted**: unchanged, except the link to the plan, which points to
   `docs/archive/PLAN.md`, and one sentence after the trust list: for HOL
   and seL4 the policy and the embedding rules grow, see the roadmap
   (decisions D1, D3).
6. **Documents.** A table: `docs/ROADMAP.md` (stages, lanes, decisions,
   work items), `docs/plans/` (one plan per item), `docs/archive/PLAN.md`
   (first-slice design), `docs/walkthrough/` (page generator), and the
   READMEs of `isabelle/`, `examples/`, `zk/`, `lean/`.
7. **Components.** Unchanged.
8. **S0: the first slice.** The current "Status" section, retitled, with
   its step table unchanged.
9. **Reproduce.** Unchanged.

## CLAUDE.md

- Line 3: read `README.md` for the idea, the flow and the status,
  `docs/ROADMAP.md` for the stages, decisions and work items, and
  `docs/archive/PLAN.md` for the design of the first slice (what the
  receipt commits to, the binding).
- "Goal in one sentence": the seL4 goal of the roadmap.
- "Milestones" becomes "Work items": work follows the numbered items of
  `docs/ROADMAP.md`, one at a time per lane (translation, proving,
  exporter); each gets a plan in
  `docs/plans/NN-<slug>.md`; each ends by updating the README status table
  and ticking the item. The seven milestones of the first slice are done
  and listed in the README section "S0: the first slice". The milestone
  list is removed (it is in `docs/archive/PLAN.md`).
- "Trust base": the link points to `docs/archive/PLAN.md`.
- "Risks and their status": one added line, the risks of the seL4 stages
  are in `docs/ROADMAP.md`.
- "Repository conventions": add `docs/` to the layout (roadmap, plans,
  archive, walkthrough).
- Unchanged: writing style, prerequisites, versions (item 3 updates them).

## Interface

No code interface. Frozen: every file except `README.md`, `CLAUDE.md`,
`docs/PLAN.md` (moved), the four other files that refer to it (path only),
and `docs/ROADMAP.md` (item 1 ticked).

## Stop conditions

- `docs/PLAN.md` is at `docs/archive/PLAN.md` with the archive line.
- No file refers to `docs/PLAN.md` except this plan, which describes the
  move.
- `README.md` has sections 1 to 9; the status table shows S0 to S6 and the
  "Now" line names item 2.
- `CLAUDE.md` has the new goal and the "Work items" section.
- Item 1 is ticked in `docs/ROADMAP.md`.
- The tag `s0-first-slice` is on GitHub and points at 3808971.
- Every gate passes, and `main` on GitHub has both commits.

## Gates

1. Every relative link, and every path in backticks whose first component
   is a top-level entry of this repository (paths of l4v or the exporter
   are not checked), in
   `README.md`, `CLAUDE.md`, `docs/ROADMAP.md`, `docs/plans/01-readme.md`,
   `docs/archive/PLAN.md`, `examples/README.md` and `isabelle/README.md`
   exists (a script that extracts them and runs `test -e`). The script's
   allow-list holds only files that a later item creates:
   `docs/EMBEDDING_DECISIONS.md`, `manifest.json` and
   `docs/plans/NN-<slug>.md`. None of them is a Markdown link.
2. `git grep -n "docs/PLAN.md"` matches only `docs/plans/01-readme.md`.
3. The theory counts 13 and 95 are recomputed by a script from the import
   closure of `src/HOL/Nat.thy` and `src/HOL/Main.thy`; the item counts per
   stage are recounted from `docs/ROADMAP.md`.
4. No contraction and no em-dash in the changed or new Markdown files
   (`grep -nE "n't|'re|'ll|'ve|—"`), apart from that pattern in this gate.
5. `bash -n examples/export-pure.sh` passes (comment-only change).
6. `(cd lean && lake build)` still passes: the receipt check runs, nothing
   it reads has moved.
7. `git diff --stat main` lists only the files in Scope.
8. Lean scan: not applicable, no Lean file changes.
9. `git ls-remote --tags origin 's0-first-slice^{}'` prints 3808971.

## Reuse audit

- `README.md`: EXTEND. The current step table becomes section 8 as it is.
- Status table: no analog in the repository (`git grep -n "| Stage"`
  finds nothing); the column names follow the statuses of the roadmap.
- `docs/ROADMAP.md`: no analog; it records the decisions and facts of the
  planning discussion of 2026-11-20 itself.
- `docs/archive/PLAN.md`: REUSE-AS-IS (`git mv`, one added line).
- `CLAUDE.md`: EXTEND.
