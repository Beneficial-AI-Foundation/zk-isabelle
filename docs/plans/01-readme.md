# Item 1: README, status table and docs layout

Source: [docs/ROADMAP.md](../ROADMAP.md), item 1, decided on 2026-11-20:

- Archive `docs/PLAN.md` in `docs/archive/`.
- Keep documentation in `docs/` where possible; `README.md` and
  `CLAUDE.md` stay at the root.
- Update the README first, with a status table that shows which stage we
  are in and the progress made.
- Archive everything about the demo: its results, walkthrough page and
  reproduction steps move to `docs/archive/first-slice.md`; the demo is
  frozen on the branch `demo` and the tag `first-slice`; the demo
  itself leaves `main` in item 2, and only Pure stays.
- The first slice is called Demo, and S0 is the setup stage: items 1 to
  6, with two new items. Item 2 removes the demo from `main` and
  reorganises the directories, item 3 is the theory dependency graph.
  Later items shift by two. Fix the scope of S4.

Repo: `Beneficial-AI-Foundation/zk-isabelle` (private), branch
`item-01-readme` off `main` at e945a23. The changes stay uncommitted until
they are approved. Then the two commits below are made, the branch is
fast-forwarded into `main`, and `main` and the tag are pushed.

## Facts checked (`main` at e945a23, 2026-11-20)

- `README.md`, `CLAUDE.md`, `examples/` and `isabelle/` have not changed
  since 3808971, so the line numbers below hold.
- `docs/PLAN.md` (93 lines) contains only external links, so it can move
  one directory down without breaking any of them.
- 11 references to `docs/PLAN.md` in 5 files: `CLAUDE.md` (4: lines 3,
  37, 43, 56), `README.md` (3: lines 73, 84, 102), `examples/README.md`
  (2: lines 8, 53), `examples/export-pure.sh` (1: line 40, a comment),
  `isabelle/README.md` (1: line 4). Nothing under `docs/walkthrough/`
  refers to it.
- The published walkthrough page links to GitHub permalinks pinned to
  3808971, so the move does not break it and it is not regenerated.
- The branch `demo` exists on GitHub at 3808971 (created on 2026-11-20,
  before this item's commits).
- `zk/README.md` and `lean/README.md` label sections "step 3" to "step 7".
  These name the steps of the first slice and stay valid.
- Theory counts for the status table, from the import closure of
  `HOL.Nat` and `HOL.Main` in Isabelle2025 (gate 3): 14 and 96, 82 of them
  beyond `Nat`. Both closures include `Tools.Code_Generator`, which
  `HOL.thy` imports from `src/Tools`.
- In l4v's ROOT files, `Lib = Word_Lib +` sessions `Basics`,
  `Eisbach_Tools`, `ML_Utils` and `Monads`, and `Monads = HOL +` sessions
  `Eisbach_Tools` and `ML_Utils`. So S4 is these five sessions, not only
  `Lib` and `Monads`. The C parser (`Simpl-VCG = Word_Lib`, `CParser =
  Simpl-VCG`) needs only `Word_Lib`.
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
3. New `docs/archive/first-slice.md`: the README's first-slice section
   (the lemma and the step table), its walkthrough paragraph and its
   Reproduce section, with links to the `demo` branch instead of relative
   paths (item 2 removes the files from `main`) and with how to check
   out the frozen demo.
4. Rewrite `README.md` (outline below).
5. Edit `CLAUDE.md` (below).
6. In `docs/ROADMAP.md`:
   - tick item 1, and say that it also archives the first slice;
   - the first slice becomes Demo, whose stage row says done and
     archived, and the setup items become S0 ("S0: setup"); only S1 to S5
     end with a review;
   - insert item 2 (remove the demo from `main`, reorganise the
     directories into `isabelle/`, `dedukti/`, `zk/`, `lean/`, `docs/`)
     and item 3 (the theory dependency graph, with a Mermaid diagram of
     the sessions in the README), and shift items 2 to 35 to 4 to 37, with
     every reference to them;
   - S4 becomes `Basics`, `Eisbach_Tools`, `ML_Utils`, `Monads` and
     `Lib`; S6 notes that its sessions are chosen in item 3 and that the
     C parser needs only `Word_Lib`;
   - items 5 (Isabelle2025-2), 6 (CI), 9 (manifest), 12 (Lean modules),
     16 (proving speed), 18 (per-theory receipts) and 20 (S1 review) no
     longer use the demo: Pure, and for item 18 a small child theory,
     take its place;
   - after review: a theory's status is the lowest status of its named
     theorems, the S1 and S2 theory counts are 14 and 96, and item 9's
     build verifies only what the repository distributes.
7. Create the annotated tag `first-slice` on 3808971, with the message
   "First slice: Pure lemma to Lean axiom via a RISC Zero receipt", and
   push it with `main`.
8. This plan is updated in place with any refinement.

Out of scope: removing the demo from `main` and reorganising the
directories (item 2); the dependency graph itself (item 3);
`docs/EMBEDDING_DECISIONS.md` (item 4); version changes (item 5); CI
(item 6); `manifest.json` and a generated status table (items 9 and 12);
regenerating the walkthrough page; the "step
N" labels in `zk/README.md` and `lean/README.md`. No code, script
behaviour, Lean file, receipt or policy changes.

## Commits

1. **Archive the first-slice plan.** Changes 1 and 2 (path-only edits
   in `README.md` and `CLAUDE.md`).
2. **Archive the demo, add the status table and the S0 items.**
   Changes 3, 4, 5, 6, 8.

Each commit leaves every link valid. Because everything stays uncommitted
until approval, the state after changes 1 and 2 is saved as a patch while
implementing, and commit 1 is made from that patch: first `git apply
--check` against `main`, then gates 1 and 2 on the resulting tree. Change
7 is a tag, not a commit; it is pushed with `main`.

## README outline

1. **Title and one line.** Unchanged: zero-knowledge proofs that an
   Isabelle proof type-checks, so that Lean can use the theorem without
   re-checking the proof.
2. **Goal.** One paragraph, replacing the `> Status:` line under the
   title: every theory of the seL4 proofs (l4v) in Lean, each Isabelle
   theorem a Lean axiom backed by a receipt; the first slice is done, its
   results are in `docs/archive/first-slice.md` and it is frozen on the
   branch `demo`; the stages and work items are in `docs/ROADMAP.md`.
3. **Status.** A "Now" line naming the current item of each active lane.
   Roadmap items are list entries without anchors, so the line links to
   the section heading. After this item: "Now: item 2, removing the demo
   from `main` and reorganising the directories", then the rest of the
   S0 (items 3 to 6, with item 5 waiting for the Isabelle2025-2
   install), linking `docs/ROADMAP.md#s0-setup`. Then the table:

   | Stage | Scope | Items done | Theories translated | Checked | Receipt |
   | --- | --- | --- | --- | --- | --- |
   | Demo | First slice, archived on the branch `demo` | done | 1 of 1 | 1 of 1 | 1 of 1 |
   | S0 | Setup: prepare the repository for S1 | 1 of 6 | | | |
   | S1 | HOL up to `Nat` | 0 of 14 | 0 of 14 | 0 of 14 | 0 of 14 |
   | S2 | HOL `Main` | 0 of 4 | 0 of 82 | 0 of 82 | 0 of 82 |
   | S3 | `Word_Lib` | 0 of 3 | counted in item 3 | | |
   | S4 | l4v `Basics`, `Eisbach_Tools`, `ML_Utils`, `Monads`, `Lib` | 0 of 3 | counted in item 3 | | |
   | S5 | seL4 RISCV64 specifications | 0 of 5 | counted in item 3 | | |
   | S6 | seL4 RISCV64 proofs | 0 of 2 | counted in item 3 | | |

   Item counts come from `docs/ROADMAP.md` (S0 items 1 to 6, S1 7 to
   20, S2 21 to 24, S3 25 to 27, S4 28 to 30, S5 31 to 35, S6 36 and 37). The
   Demo theory is `ZK_Demo.Demo`, whose named theorem `imp_distrib` is the
   one Lean axiom. Two sentences under the table: "Theories translated"
   is the translation lane's progress, "Checked" and "Receipt" the proving
   lane's, and a theory counts in a column only when all its named
   theorems have that status (as defined in the roadmap); the table is
   updated by hand until it is generated from `manifest.json` (item 12).
4. **Idea**, **Flow** (the Mermaid diagram and the table) and **What has
   to be trusted**: unchanged, except the link to the plan, which points to
   `docs/archive/PLAN.md`, and one sentence after the trust list: for HOL
   and seL4 the policy and the embedding rules grow, see the roadmap
   (decisions D1, D3).
5. **Documents.** A table: `docs/ROADMAP.md` (stages, lanes, decisions,
   work items), `docs/plans/` (one plan per item),
   `docs/archive/first-slice.md` (results of the first slice, walkthrough
   page, reproduction), `docs/archive/PLAN.md` (first-slice design),
   `docs/walkthrough/` (page generator), and the READMEs of `isabelle/`,
   `examples/`, `zk/`, `lean/`.
6. **Components.** Unchanged.

The walkthrough paragraph, the "Status" section of the first slice and
"Reproduce" move to `docs/archive/first-slice.md` (change 3).

## CLAUDE.md

- Line 3: read `README.md` for the idea, the flow and the status,
  `docs/ROADMAP.md` for the stages, decisions and work items, and
  `docs/archive/PLAN.md` for the design of the first slice (what the
  receipt commits to, the binding).
- "Goal in one sentence": the seL4 goal of the roadmap.
- "Milestones" becomes "Work items": work follows the numbered items of
  `docs/ROADMAP.md`, one at a time per lane (translation, proving,
  exporter); each gets a plan in `docs/plans/NN-<slug>.md`; each ends by
  updating the README status table and ticking the item. The seven
  milestones of the first slice are done; their results are in
  `docs/archive/first-slice.md`, their design in `docs/archive/PLAN.md`,
  and the first slice is frozen on the branch `demo`. The milestone list
  is removed.
- "Trust base": the link points to `docs/archive/PLAN.md`; item 1 says
  that the guest commits the file hashes, the declarations without a body
  and the rewrite rules, and the verifier checks them against the
  reviewed policy (the guest does not check an allow-list itself).
- "Risks and their status": one added line, the risks of the seL4 stages
  are in `docs/ROADMAP.md`.
- "Repository conventions": add `docs/` to the layout (roadmap, plans,
  archive, walkthrough); "Each milestone has a check script; the README
  section Reproduce lists them" becomes "Each step of the first slice has
  a check script; `docs/archive/first-slice.md` lists them", run until
  item 2 removes the demo from `main`.
- Unchanged: writing style, prerequisites, versions (item 5 updates them).

## Interface

No code interface. Frozen: every file except `README.md`, `CLAUDE.md`,
`docs/PLAN.md` (moved), the four other files that refer to it (path only),
the new `docs/archive/first-slice.md`, `docs/ROADMAP.md` (change 6) and
this plan (change 8).

## Stop conditions

- `docs/PLAN.md` is at `docs/archive/PLAN.md` with the archive line.
- No file refers to `docs/PLAN.md` except this plan, which describes the
  move.
- `docs/archive/first-slice.md` has the lemma, the step table, the
  walkthrough link and the reproduction steps from the `demo` branch.
- `README.md` has the sections Goal, Status, Idea, Flow, What has to be
  trusted, Documents and Components, and nothing else about the demo; the
  status table shows Demo and S0 to S6, and the "Now" line names
  item 2.
- `CLAUDE.md` has the new goal and the "Work items" section.
- `docs/ROADMAP.md` has 37 items numbered 1 to 37 with items 1 to 6 in
  S0, item 1 ticked, item 2 the demo removal, item 3 the
  dependency graph, and every reference renumbered.
- The tag `first-slice` is on GitHub and points at 3808971.
- Every gate passes, and `main` on GitHub has both commits.

## Gates

1. Every relative link, and every path in backticks whose first component
   is a top-level entry of this repository (paths of l4v or the exporter
   are not checked), in `README.md`, `CLAUDE.md`, `docs/ROADMAP.md`,
   `docs/plans/01-readme.md`, `docs/archive/PLAN.md`,
   `docs/archive/first-slice.md`, `examples/README.md` and
   `isabelle/README.md` exists, and so does every anchor (GitHub heading
   slugs). The script checks inline links, reference-style link
   definitions and links to an anchor in the same file, and is tested on
   a broken example of each. The script's allow-list holds only files
   that a later item creates: `docs/EMBEDDING_DECISIONS.md`,
   `docs/graph/`, `manifest.json` and `docs/plans/NN-<slug>.md`. None of them is a
   Markdown link. Named exemptions: `examples/pure.dk` in `CLAUDE.md`,
   `docs/archive/PLAN.md` and this plan (a file of the kontroli-rs
   repository) and `docs/PLAN.md` in this plan (the old path).
2. `git grep -n "docs/PLAN.md"` matches only `docs/plans/01-readme.md`.
3. The theory counts are recomputed with the script below, run as
   `python3 closure.py ~/Isabelle2025 HOL.Nat HOL.Main`, which must print
   14, 96 and 82. The roadmap's items are numbered 1 to 37 without gaps,
   every "item N" reference in the roadmap, the README and this plan names
   an existing item, and the items per stage (S0 6, S1 14, S2 4, S3 3,
   S4 3, S5 5, S6 2) match
   the status table.

   <details><summary>closure.py</summary>

   ```python
   """Import closure of an Isabelle theory, counting every theory file reached.

   Usage: python3 closure.py ISABELLE_HOME HOL.Nat HOL.Main
   Resolves session-qualified names (HOL.X -> src/HOL/X.thy, Tools.X ->
   src/Tools/X.thy), quoted paths ("~~/src/..."), and plain names relative to
   the importing theory's directory. Pure is the parent session and is not
   counted.
   """
   import os, re, sys
   home = sys.argv[1]
   sessions = {"HOL": "src/HOL", "Tools": "src/Tools", "Pure": None}
   def strip_comments(s):
       while True:
           t = re.sub(r"\(\*(?:(?!\(\*).)*?\*\)", "", s, flags=re.S)
           if t == s: return s
           s = t
   def resolve(tok, cur_dir):
       tok = tok.strip('"')
       if tok == "Pure" or tok.startswith("Pure."): return None
       if tok.startswith("~~/"):
           p = os.path.join(home, tok[3:])
       elif "." in tok and "/" not in tok:
           sess, name = tok.split(".", 1)
           if sess not in sessions: raise SystemExit(f"unknown session {sess} in {tok}")
           if sessions[sess] is None: return None
           p = os.path.join(home, sessions[sess], name)
       else:
           p = os.path.join(cur_dir, tok)
       p = os.path.normpath(p + ".thy")
       if not os.path.exists(p): raise SystemExit(f"cannot resolve {tok} from {cur_dir}")
       return p
   def imports(path):
       s = strip_comments(open(path, encoding="utf-8", errors="ignore").read())
       m = re.search(r"\bimports\b(.*?)\b(begin|keywords|abbrevs)\b", s, re.S)
       if not m: return []
       toks = re.findall(r'"[^"]+"|[^\s"]+', m.group(1))
       return [r for r in (resolve(t, os.path.dirname(path)) for t in toks) if r]
   def closure(start):
       seen, todo = set(), [start]
       while todo:
           p = todo.pop()
           if p in seen: continue
           seen.add(p); todo.extend(imports(p))
       return seen
   res = {}
   for name in sys.argv[2:]:
       res[name] = closure(resolve(name, home))
       outside = sorted(os.path.relpath(p, home) for p in res[name] if not p.startswith(os.path.join(home, "src/HOL") + "/"))
       print(f"{name}: {len(res[name])} theories; outside src/HOL: {outside}")
   if len(sys.argv) == 4:
       a, b = (res[n] for n in sys.argv[2:])
       print(f"{sys.argv[3]} beyond {sys.argv[2]}: {len(b - a)}; subset: {a <= b}")
   ```

   </details>
4. No contraction and no em-dash in the changed or new Markdown files:
   `grep -nE "n't|'re|'ll|'ve|—" FILES | grep -v 'grep -nE'` prints
   nothing (the second grep drops this line, which holds the pattern).
5. `bash -n examples/export-pure.sh` passes (comment-only change).
6. `(cd lean && lake build)` still passes: the receipt check runs, nothing
   it reads has moved.
7. `git diff --stat main` lists only the files in Scope.
8. Lean scan: not applicable, no Lean file changes.
9. `git ls-remote --tags origin 'first-slice^{}'` prints 3808971.

## Reuse audit

- `README.md`: EXTEND.
- Status table: EXTEND the stage table of `docs/ROADMAP.md`, the only
  other stage table (`git grep -n -F "| Stage"`): same stages, with
  progress columns named after the roadmap's statuses.
- `docs/archive/first-slice.md`: REUSE-AS-IS of the README's first-slice
  section, walkthrough paragraph and Reproduce section, with links
  rewritten to the `demo` branch.
- `docs/ROADMAP.md`: no analog; it records the decisions and facts of the
  planning discussion of 2026-11-20 itself.
- `docs/archive/PLAN.md`: REUSE-AS-IS (`git mv`, one added line).
- `CLAUDE.md`: EXTEND.
