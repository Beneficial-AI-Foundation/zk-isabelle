# zk-isabelle roadmap

*Last updated 2026-12-15.*

**Goal: every theory of the seL4 proofs (l4v) in Lean**, each Isabelle
theorem a Lean axiom backed by a RISC Zero receipt showing that Kontroli
checked its proof. The first slice, one Pure lemma from Isabelle to a Lean
axiom, is done; its plan is archived in
[archive/PLAN.md](archive/PLAN.md).

This document fixes the stages, the lanes, the decisions and the ordered
work items. Where we are is in the status table of the
[README](../README.md). Each item gets an executable plan in
[plans/](plans/) when it starts.

## How to run an item

- **[ready]**: run `/implement docs/ROADMAP.md item N`. The skill refines
  the item into `docs/plans/NN-<slug>.md`, asks for approval, then
  implements.
- **[needs design]**: first ask for a plan ("draft the plan for item N").
  The plan session researches, asks the open questions and writes
  `docs/plans/NN-<slug>.md`; then run `/implement` on that file.
- **[you]**: the item needs something only you can do (install software,
  start a RunPod pod, approve spending or a post). The item says what.
- Each item also names its lane: **[T]** translation, **[P]** proving,
  **[E]** exporter, or **[S]** shared by both lanes. Two workers can run
  at once, one on each lane.
- Every item ends by updating the README status table and ticking the
  item here. The last item of each of S1 to S5 is a review that updates this
  document from what the stage measured.

## Decisions (2026-11-20)

| # | Decision |
| --- | --- |
| D1 | One receipt per Isabelle theory. Its journal commits the hash of the theory's interface (every declaration, definition and theorem statement, no proofs) and the hashes of its parents' interfaces. The verifier links the chain, so a base theory is proved once and theories prove in parallel. One Lean module per theory, one axiom per named theorem. |
| D2 | Stages follow seL4's import path (below), RISCV64 only, the architecture of the Secure Stack. No maths track. |
| D3 | Shallow embedding with proved alignments, recorded in `docs/EMBEDDING_DECISIONS.md` (item 4). Isabelle constants become opaque Lean constants by default, and their defining equations come in as receipt-backed axioms. A constant or type is mapped to an existing Lean one (`nat` to `Nat`) only with a Lean proof that the Lean one satisfies the Isabelle definition. Example of the danger: Isabelle's `div` on `int` rounds down, Lean's `Int` division is Euclidean, so mapping one to the other would let Lean prove `False`. |
| D4 | Our Rust translator (`zk/verifier/src/lean.rs`), extended with a mapping table, produces the Lean text. Lambdapi `stt_lean` is a second, independent route used to cross-check it. Reasons: the Lake build regenerates every module on every build without an OCaml toolchain, and the same code can later run inside the guest. |
| D5 | The repository is public (since 2026-11-19; confirmed on 2026-12-15), so pushing a commit to it publishes its contents. Until item 31 settles the licences, nothing generated from the content of l4v's GPL-2.0-only files (by their SPDX tags: almost all of `spec/` and `proof/`, and one file of `lib/`), such as Dedukti exports, receipts and Lean modules, is pushed or shared outside BAIF in any other way. The theory graph (`docs/graph/`) records only the names, paths, sizes and imports of l4v's theories, not their content. The docs site is a claude.ai page generated from the repository (item 15); GitHub Pages is now also possible. |
| D6 | Proving runs on RunPod, on BAIF's account: execute-mode cycle counts first (free), then one pod to measure speed (item 17), then the S1 receipts. Boundless, RISC Zero's prover market, is cheaper per cycle by its own figures but is paid on-chain and takes public inputs; it is reconsidered at the S2 review (item 24) with the measured numbers. No hardware purchase. |
| D7 | Isabelle2025-2, the version seL4's verification manifest pins, with l4v pinned to the manifest's commit. The exporter's master branch supports 2025-2, not 2026. |
| D8 | Two lanes: translation runs one stage ahead of proving (below). The Lean files do not change when a receipt arrives; receipt details go into `manifest.json`. |

## Stages

A theory's status is the lowest status of its named theorems, in the
order `translated`, `checked`, `receipt`. A theorem that cannot reach a
status (for example one proved `by eval`, which the full export leaves
out) keeps its theory below that status, and the stage review decides how
to close it. A theory with no named theorems (for example `HOL.Try0`,
which holds only ML code) takes its status from its Lean module, its
native check and its receipt. A stage is **translated** when every named
theorem of its theories is a Lean axiom (any status) and its alignments
are proved. It is **proved** when every one of its theories has status
`receipt`.

| Stage | Scope | Alignments and notes |
| --- | --- | --- |
| Demo | First slice: one Pure lemma, one receipt, one Lean axiom | Done on 2026-11-19; archived on the branch `demo` and in `docs/archive/first-slice.md` |
| S0 | Setup: prepare the repository for S1 (items 1 to 6) | No theories of its own |
| S1 | HOL up to `Nat` (15 theories, counting `Tools.Code_Generator`; the exporter emits all of them today, item 5) | `nat` with Lean `Nat` |
| S2 | HOL `Main` (98 theories, 83 beyond S1) | `int`, `list`, `option`, `set`, products. Proving needs the exporter to reach `Main` (item 21) |
| S3 | `Word_Lib` (l4v's copy of the AFP entry), the 8 HOL-Library theories the graph puts in S3 (item 25), HOL-Eisbach (67 theories) | `'a::len word` with Lean `BitVec` |
| S4 | l4v `Basics`, `Eisbach_Tools`, `ML_Utils`, `Monads` and `Lib` (145 theories) | The nondeterministic state monad and its Hoare logic |
| S5 | seL4 RISCV64 specifications: machine, `ExecSpec`, `ASpec` (117 theories) | seL4's own axioms marked as assumptions |
| S6 | seL4 RISCV64 proofs, sessions chosen in item 3: functional correctness (`AInvs`, `Refine`, `CRefine`) and security (`Access`, `InfoFlow`, `InfoFlowC`), with what they import: the C parser, AutoCorres, `CSpec` (377 theories) | seL4's top-level theorems. The C parser (`Simpl-VCG`, `CParser`) needs only `Main`, `Word_Lib` and one theory each of `Basics` and `ML_Utils`, so it can be translated alongside S4 and S5 |

Every stage sits on the one before: every l4v session builds on HOL
`Main`, `Lib` builds on `Word_Lib`, `Basics` and `Monads`, the
specifications on `Lib`, the proofs on the specifications. Item 3 draws
the full graph: the README shows the counts and the sessions, and
[graph/](graph/README.md) holds the graph, how it is made, and the pins.
Of the 427 theories of S1 to S5, the chosen S6 sessions need 379; the
others (for example `Word_Lib.Examples`) are in a stage only because their
session is.

## Lanes

```
             S1          S2          S3          S4          S5
Translate   [T1] ─────▶ [T2] ─────▶ [T3] ─────▶ [T4] ─────▶ [T5] ...
              │           │           │           │
              ▼ hand over ▼           ▼           ▼
Prove        ··········· [P1] ─────▶ [P2] ─────▶ [P3] ─────▶ [P4] ...
```

- **Translation lane (T).** For each stage: a statements-only export (no
  proof terms needed), one Lean module per theory, the alignment proofs.
  Status `translated`. When a stage is translated, it is handed over to
  the proving lane and the translation lane starts the next stage.
- **Proving lane (P).** For each stage handed over: the full export and
  the native check on our machine (status `checked`), then receipts on
  RunPod (status `receipt`). The native check costs minutes, so export
  and checking failures show up before any GPU time is paid for.
- **Exporter lane (E).** Makes `isabelle_dedukti` reach `Main` and produce
  smaller files. It blocks only the proving lane, from S2 on; the
  translation lane uses statements-only exports and can run ahead to S5.
- **Shared items (S)** serve both lanes: how HOL's axioms are handled, the
  interface format and the manifest.

Why the lanes are independent: a receipt attests a theory's Dedukti
interface, not its Lean text. When the translator improves in a later
stage, the Lean files of earlier stages are regenerated from their
interfaces, and their receipts stay valid. Within a stage, the proving
lane need not wait for parents' receipts: each receipt names its parents'
interface hashes, so any theory can be proved once it is `checked`.

The Lake build regenerates every module from its theory's interface and
compares it with the file on disk; for a `receipt` theory it also verifies
the receipt and the interface hash. An axiom report lists, for a Lean
theorem, which Isabelle theorems it uses and their status, and which are
seL4 assumptions.

## Known risks

- **The exporter has never reached `Main`.** It stops after
  `Set_Interval`; `List` builds with proofs but is not exported. Item 21.
- **Size.** Exported proofs grow faster than the theories. The
  exporter's own benchmark sizes over our line counts give about 2 KB of
  `.dk` per Isabelle line for `Groups`, 17 KB up to `Set_Interval`, and
  about 95 KB per line for the four theories between `Int` and
  `Set_Interval`. The 804 theories of S1 to S6 have 538,945 lines (items 3
  and 5). Assuming 17 to 100 KB per line gives about 9 to 54 GB of `.dk`;
  assuming further that HOL and l4v cost as many guest cycles per byte as
  Pure (about 560: 27.2 million cycles for 48 KB), that is 5×10¹² to
  3×10¹³ guest cycles. A weak
  extrapolation: automation-heavy l4v proofs may cost more per line.
  Items 7, 17, 21.
- **Guest memory.** The guest holds every checked file in memory. HOL up
  to `Nat` is 118 MB of normalised `.dk` on Isabelle2025-2 (item 5; the
  exporter's benchmark gives 106M for `HOL_Nat_wp`); it is untested in
  the guest. Item 7.
- **One oracle on the RISCV64 path.** `spec/machine/RISCV64/MachineOps.thy`
  proves `upto0_7_def` `by eval` (the code generator's oracle), so nothing
  that depends on it can be exported with proofs until it is reproved.
  Item 32.
- **seL4's own axioms.** l4v axiomatizes `irq_oracle_max_irq`,
  `kernel_data_refs` and the kernel initialisation. They become Lean
  axioms marked as seL4 assumptions, not receipt-backed. Items 32, 36.
- **Licences.** l4v's `lib/` is BSD-2-Clause; `spec/` and `proof/` are
  GPL-2.0-only, and so would be Lean modules generated from them. Item 31.
- **Isabelle2026.** seL4's Isabelle fork already has Isabelle2026 tags;
  the exporter does not support it yet.

## Work items

### S0: setup

The demo (the first slice) is frozen on the branch `demo` and the tag
`first-slice`, both at commit 3808971, which the walkthrough page also
pins; its results are in `docs/archive/first-slice.md`. Item 2 removes it
from `main` and keeps Pure, the parent of every HOL session. S0 prepares
the repository for S1 and has no theories of its own.

- [x] **1. README, status table and docs layout.** [S] [ready] Also moves
  the demo's results to `docs/archive/first-slice.md` and tags the demo as
  `first-slice`. Plan:
  [plans/01-readme.md](plans/01-readme.md).
- [x] **2. Remove the demo from `main` and reorganise the directories.**
  [S] [needs design] Keep Pure and the pipeline; remove what only the
  demo uses: the `ZK_Demo` session and `isabelle/check.sh`,
  `examples/demo/` and `export-demo.sh`, the demo receipts and
  `zk/receipts/`, `zk/prove.sh` and `zk/verify.sh`, `Imported.lean`,
  `Demo.lean`, `check-binding.sh`, the demo-specific checker tests and
  `docs/walkthrough/` (the page stays published; its generator stays on
  `demo`). Rename `examples/` to `dedukti/`; `zk/execute.sh` and the
  checker tests run on Pure and its broken fixture only; `lean/` keeps a
  Lake project skeleton until item 12. Top level: `isabelle/`, `dedukti/`,
  `zk/`, `lean/`, `docs/`. Until item 18 re-proves Pure, `main` has no
  receipt; the receipt code stays and is proven on `demo`. The ML check in
  the demo theory that rejects oracles and missing proof terms stays on
  `demo` for item 7 to reuse. Depends on 1. Done when nothing on `main`
  refers to the demo except the archive, and the checker tests, the Pure
  export and execute mode pass. Plan:
  [plans/02-remove-demo.md](plans/02-remove-demo.md).
- [x] **3. Theory dependency graph.** [S] [ready] [you: choose the S6
  sessions] A generator that reads the ROOT files of Isabelle and of l4v
  at its pinned commit with `L4V_ARCH=RISCV64`, resolves every import
  (failing on any it cannot resolve), and writes a JSON graph (theory,
  session, stage, file, lines, imports) and an interactive page: the
  sessions, a drill-down to their theories, a filter by stage, and the
  closure of any theory. A theory is essential when it is in the import
  closure of the seL4 sessions chosen for S6; the page shows what each
  candidate session (functional correctness, security, capDL, binary
  verification) would add. Also writes a Mermaid diagram of the needed
  sessions, coloured by stage, into the README. The generator lives in
  `docs/graph/`. Gives exact theory counts for every stage, the parents
  for the manifest (item 9) and the order of work. Depends on 2. Done when
  every import resolves apart from files generated by the seL4 build, the
  S6 sessions are chosen, the counts and the diagram are in the README,
  and the page is shared with the org. Plan:
  [plans/03-theory-graph.md](plans/03-theory-graph.md).
- [x] **4. `docs/EMBEDDING_DECISIONS.md` skeleton, and non-empty type
  variables.** [T] [ready] General rules G1 to G6 and the soundness rule
  of D3; an interpretation table (Isabelle type or constant, Lean
  counterpart, trusted or proved, alignment lemma); per-theory notes. Its
  first entries are the rules `lean.rs` applies today (`prop` to `Prop`,
  `⟹` to `→`, `⋀` to `∀`). Before they are recorded, fix the rule for
  type variables
  ([issue 6](https://github.com/Beneficial-AI-Foundation/zk-isabelle/issues/6)).
  - **The bug.** `lean.rs` translates a type binder to `∀ (x : Type)`,
    which admits empty types. The checked Pure theorem
    `(⋀x::'a. PROP P) ⟹ PROP P` therefore becomes a Lean axiom that
    proves `False`.
  - **The fix.** The binder becomes `∀ (x : Type) [Nonempty x]`, with a
    unit test on that statement. The demo's axiom has no type binder, so
    it does not change.
  - **For HOL.** Issue 6 also gives two rules for HOL: `HOL.type_class a`
    becomes `Nonempty a`, and constants become `opaque`. The file records
    them, and item 11 implements them.

  Depends on 2, which also edits `lean.rs`. Done when:
  - the file exists and the README links it;
  - every rule `lean.rs` applies is in it;
  - the type-variable test passes;
  - issue 6 is closed.

  Plan: [plans/04-embedding-decisions.md](plans/04-embedding-decisions.md);
  the record: [EMBEDDING_DECISIONS.md](EMBEDDING_DECISIONS.md).
- [x] **5. Move to Isabelle2025-2.** [S] [ready] [you: install
  Isabelle2025-2] Re-register `isabelle_dedukti` and re-export Pure. If a
  `.dk` file changes, regenerate the Pure policy. Update the versions in
  `CLAUDE.md`. Depends on 2. Done when the Pure export, the checker tests
  and execute mode pass on 2025-2, and the theory graph is regenerated on
  2025-2 (`pins.isabelle` in `docs/graph/config.json`). Plan:
  [plans/05-isabelle2025-2.md](plans/05-isabelle2025-2.md).
- [x] **6. CI.** [S] [ready] A GitHub Actions workflow that runs the
  checker tests on the Pure fixtures, builds the host and the verifier,
  and runs `lake build`, which verifies receipts once item 18 adds them.
  No Isabelle and no proving in CI. Depends on 5. Done when the workflow
  passes on `main`. Plan: [plans/06-ci.md](plans/06-ci.md); the workflow:
  [`.github/workflows/ci.yml`](../.github/workflows/ci.yml). Passed on
  `main` on 2026-12-15: [run 49503422732](https://github.com/Beneficial-AI-Foundation/zk-isabelle/actions/runs/49503422732).

### S1: HOL up to `Nat`

Shared, first:

- [ ] **7. Export `HOL_Groups_wp` and `HOL_Nat_wp`, count cycles.** [S]
  [ready] The sessions are defined in `isabelle_dedukti/examples/ROOT`;
  the exporter's `HOL.patch` is not needed (it touches `List` and later).
  Normalise, check natively, run the guest in execute mode. Check that
  every named theorem of the exported theories is present, since the
  exporter exits with status 0 and leaves out a theorem whose proof
  fails. Record `.dk` size, native check time, guest memory, cycles and
  segments, and save the journal's body-less declarations for item 8. Large exports are not
  committed: they go to a gitignored directory and their hashes into the
  manifest (item 9); `dedukti/` keeps only small fixtures. Depends on 5.
  Done when the numbers are in `zk/README.md`.
- [ ] **8. HOL's axioms.** [S] [needs design] For HOL the body-less
  declarations are no longer a fixed list of 30. Classify them: HOL's base
  axioms, typedef axioms, overloaded instance definitions, class axioms,
  `axiomatization`. Decide how each kind is translated to Lean (for the
  translation lane) and what the guest and the policy check (for the
  proving lane), for example that a typedef axiom has the definitional
  shape. Depends on 7.
- [ ] **9. Theory interfaces and the manifest.** [S] [needs design] The
  interface of a theory (every declaration, definition and theorem
  statement, canonically printed) and its hash; `manifest.json`, one
  record per theory: stage, source file and hash, Isabelle version,
  parents, export (exporter commit, size, hash), interface hash, Lean
  module (translator commit, mapping-table hash, file hash), status, native
  check, receipt (file, hash, image ID, cycles, where it was proved, time,
  cost) and counts; the Lake check driven by the manifest. The build
  verifies everything the repository distributes: each interface against
  its hash, each Lean module against its interface and, for status
  `receipt`, the receipt itself, so the manifest cannot claim more than
  those files show. The source and export hashes are provenance: they are
  checked when a theory is exported, since the large exports are not in
  the repository. Pure is the first entry. Depends on 7.

Translation lane (T1):

- [ ] **10. Statements-only export.** [T] [needs design] A mode of
  `isabelle_dedukti` that writes statements and definitions without
  proofs, with the same names and encoding as the full export. Open: where
  our patch lives (a fork, or a contribution upstream). Depends on 5. Done
  when its statements equal those of the full export for `HOL_Groups_wp`
  and `HOL_Nat_wp`.
- [ ] **11. Translator v2.** [T] [needs design] The mapping table and the
  HOL rules of item 4: types and type variables (non-empty, issue 6),
  HOL's connectives and
  equality, opaque constants, definitions, type classes as predicates over
  explicit operations, the kinds of axiom of item 8. Depends on 4, 8. Done
  when every named theorem of `HOL_Groups_wp` translates and its module
  compiles.
- [ ] **12. Lean modules for HOL up to `Nat`.** [T] [ready after 9 to 11]
  One module per theory, status `translated`; beside each module a
  provenance file with one record per declaration: Isabelle and Lean
  names, kind, source position, hashes of the Dedukti and Lean statements,
  the embedding rules and mapping entries applied, status, and the
  Lambdapi cross-check result (item 14). Status is per declaration: a
  theorem is receipt-backed only if its statement is in the interface the
  receipt attests, so a theorem missing from the full export (for example
  one proved `by eval`) stays `translated`. Docstrings and the README
  status table are generated from these records. The axiom report. Done
  when `lake build` passes and the report runs on a sample theorem.
- [ ] **13. Align `nat` with Lean `Nat`.** [T] [ready after 12] Prove in
  Lean that `Nat` and its operations satisfy the Isabelle definitions; the
  interpretation table moves those entries from trusted to proved.
- [ ] **14. Lambdapi cross-check.** [T] [ready after 12] [you: `opam
  install lambdapi`] Translate the same theories with `stt_lean` and
  compare with ours, names aside. Record every difference.
- [ ] **15. Docs page.** [T] [ready after 12] Overview, status, embedding
  rules and trust base, generated from the repository like the walkthrough
  (D5).

Hand-over: S1 is translated when items 12 and 13 are done.

Proving lane (P1). Items 16 to 18 prepare the lane and can start any
time; item 19 starts at the hand-over.

- [ ] **16. Reproducible guest image ID.** [P] [ready] Build the guest
  with RISC Zero's Docker build, so anyone gets the same image ID. Done
  when two builds on different machines, or a clean container, give the
  same ID.
- [ ] **17. Measure proving speed on RunPod.** [P] [ready] [you: start one
  RTX 4090 or L40S pod on BAIF's account for about an hour] Build the host
  with CUDA, prove a receipt for Pure, record time and cost, and estimate the
  cost of S1 and of later stages. Done when the numbers are in
  `zk/README.md`.
- [ ] **18. Per-theory receipts.** [P] [needs design] The guest commits
  the theory's interface hash and its parents' interface hashes; the
  verifier links the chain; the policy of item 8. Depends on 8, 9. Done
  when it works on Pure and a small child theory (for example
  `Tools.Code_Generator`, a 63-line theory that HOL imports directly), and
  `lake build` verifies their receipts.
- [ ] **19. Receipts for HOL up to `Nat`.** [P] [ready after 16 to 18
  and the hand-over] [you: approve the spending] Full export, native
  check, proving on RunPod. Statuses become `checked`, then `receipt`.
- [ ] **20. S1 review.** Update this document from the S1 measurements
  and split the S2 items.

### S2: HOL `Main`

- [ ] **21. Exporter reaches `Main`.** [E] [needs design] Why `List` and
  later are not exported (time, memory, size or specific constructs), and
  the fix: in the exporter, with term sharing in the output, or with
  Isabelle's new proof export that Makarius Wenzel is working on. Any
  contact with Deducteam goes through you. Starts during S1, after 5;
  blocks item 23 only.
- [ ] **22. Translate `Main`.** [T] Status `translated` for the 83
  theories of S2; align `int`, `list`, `option`, `set` and products. Split at
  item 20.
- [ ] **23. Receipts for `Main`.** [P] Split at item 20.
- [ ] **24. S2 review.** Includes the choice between RunPod and Boundless
  for the later stages (D6).

### S3: `Word_Lib`

- [ ] **25. Translate `Word_Lib`.** [T] [needs design] Use the l4v pin
  of `docs/graph/config.json` (item 3); translate `Word_Lib`, the eight
  HOL-Library theories that `docs/graph/graph.json` puts in S3
  (`Cardinality`, `Numeral_Type`, `Phantom_Type`, `Prefix_Order`,
  `Signed_Division`, `Sublist`, `Type_Length`, `Word`) and HOL-Eisbach;
  align `'a::len word` with `BitVec`.
- [ ] **26. Receipts for S3.** [P]
- [ ] **27. S3 review.**

### S4: l4v `Lib` and `Monads`

- [ ] **28. Translate `Basics`, `Eisbach_Tools`, `ML_Utils`, `Monads` and
  `Lib`.** [T] With `HOL-Library.Monad_Syntax`, which the graph puts in
  S4. Split at item 27.
- [ ] **29. Receipts for S4.** [P]
- [ ] **30. S4 review.**

### S5: seL4 RISCV64 specifications

- [ ] **31. Licences.** [S] [needs design] [you: decide] The licence of
  our code, and GPL-2.0-only for modules generated from l4v's `spec/` and
  `proof/`. Before anything generated from their content is pushed or
  shared outside BAIF (D5). The non-GPL part (a licence file for our own
  code, and the notices for the Isabelle and l4v `lib/` material the
  repository holds) comes forward to the item after item 6, by the ruling
  of 2026-12-15.
- [ ] **32. Oracles and assumptions.** [S] [needs design] Reprove
  `upto0_7_def` without `eval` (a local patch, or a pull request to l4v
  that you approve), so the proving lane can export it; mark
  `irq_oracle_max_irq` and other axiomatizations as seL4 assumptions in
  the translation lane.
- [ ] **33. Translate machine, `ExecSpec` and `ASpec`.** [T] Split at
  item 30.
- [ ] **34. Receipts for S5.** [P]
- [ ] **35. S5 review.**

### S6: seL4 RISCV64 proofs

- [ ] **36. Translate `AInvs`, `Refine`, the C parser and `CSpec`,
  `CRefine`.** [T] Split at item 35. The kernel initialisation axioms of
  `KernelInit_AI`, `KernelInit_R` and `Init_C` are seL4 assumptions.
- [ ] **37. Receipts for S6.** [P]

### Later, not scheduled

- Translation inside the guest, so the receipt also attests the Lean text.
- A stable interface for FVS and VeriLib (entry points, file locations,
  exit codes).
- Testing mapped Lean functions against Isabelle on sample values, before
  their alignment proofs exist.
