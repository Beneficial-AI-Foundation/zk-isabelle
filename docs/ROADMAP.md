# zk-isabelle roadmap

*Last updated 2026-11-20.*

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
  item here. The last item of every stage is a review that updates this
  document from what the stage measured.

## Decisions (2026-11-20)

| # | Decision |
| --- | --- |
| D1 | One receipt per Isabelle theory. Its journal commits the hash of the theory's interface (every declaration, definition and theorem statement, no proofs) and the hashes of its parents' interfaces. The verifier links the chain, so a base theory is proved once and theories prove in parallel. One Lean module per theory, one axiom per named theorem. |
| D2 | Stages follow seL4's import path (below), RISCV64 only, the architecture of the Secure Stack. No maths track. |
| D3 | Shallow embedding with proved alignments, recorded in `docs/EMBEDDING_DECISIONS.md` (item 2). Isabelle constants become opaque Lean constants by default, and their defining equations come in as receipt-backed axioms. A constant or type is mapped to an existing Lean one (`nat` to `Nat`) only with a Lean proof that the Lean one satisfies the Isabelle definition. Example of the danger: Isabelle's `div` on `int` rounds down, Lean's `Int` division is Euclidean, so mapping one to the other would let Lean prove `False`. |
| D4 | Our Rust translator (`zk/verifier/src/lean.rs`), extended with a mapping table, produces the Lean text. Lambdapi `stt_lean` is a second, independent route used to cross-check it. Reasons: the Lake build regenerates every module on every build without an OCaml toolchain, and the same code can later run inside the guest. |
| D5 | The repository stays private. The docs site is an org-shared claude.ai page generated from the repository; GitHub Pages from a private repository on the Team plan would be public. |
| D6 | Proving runs on RunPod, on BAIF's account: execute-mode cycle counts first (free), then one pod to measure speed (item 15), then the S1 receipts. Boundless, RISC Zero's prover market, is cheaper per cycle by its own figures but is paid on-chain and takes public inputs; it is reconsidered at the S2 review (item 22) with the measured numbers. No hardware purchase. |
| D7 | Isabelle2025-2, the version seL4's verification manifest pins, with l4v pinned to the manifest's commit. The exporter's master branch supports 2025-2, not 2026. |
| D8 | Two lanes: translation runs one stage ahead of proving (below). The Lean files do not change when a receipt arrives; receipt details go into `manifest.json`. |

## Stages

A stage is **translated** when every named theorem of its theories is a
Lean axiom with status `translated` and its alignments are proved. It is
**proved** when every one of its theories has status `receipt`.

| Stage | Scope | Alignments and notes |
| --- | --- | --- |
| S0 | Pure demo: one lemma, one receipt, one Lean axiom | Translated and proved 2026-11-19; items 1 to 4 finish it |
| S1 | HOL up to `Nat` (13 theories; the exporter handles it today) | `nat` with Lean `Nat` |
| S2 | HOL `Main` (95 theories, 82 beyond S1) | `int`, `list`, `option`, `set`, products. Proving needs the exporter to reach `Main` (item 19) |
| S3 | `Word_Lib` (l4v's copy of the AFP entry), the 8 HOL-Library theories l4v uses, HOL-Eisbach | `'a::len word` with Lean `BitVec` |
| S4 | l4v `Lib` and `Monads` | The nondeterministic state monad and its Hoare logic |
| S5 | seL4 RISCV64 specifications: machine, `ExecSpec`, `ASpec` | seL4's own axioms marked as assumptions |
| S6 | seL4 RISCV64 proofs: `AInvs`, `Refine`, then the C parser, `CSpec`, `CRefine` | seL4's top-level theorems |

Every stage sits on the one before: every l4v session builds on HOL
`Main`, `Lib` builds on `Word_Lib` and `Monads`, the specifications on
`Lib`, the proofs on the specifications.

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
  `Set_Interval`; `List` builds with proofs but is not exported. Item 19.
- **Size.** Exported proofs grow faster than the theories: about 2 KB of
  `.dk` per Isabelle line for `Groups`, 17 KB up to `Set_Interval`. RISCV64
  l4v plus `Main` is about 550,000 lines, so a weak extrapolation gives
  9 to 55 GB of `.dk` and 5×10¹² to 3×10¹³ guest cycles. Items 5, 15, 19.
- **Guest memory.** The guest holds every checked file in memory; 106 MB
  for `Nat` is untested. Item 5.
- **One oracle on the RISCV64 path.** `spec/machine/RISCV64/MachineOps.thy`
  proves `upto0_7_def` `by eval` (the code generator's oracle), so nothing
  that depends on it can be exported with proofs until it is reproved.
  Item 30.
- **seL4's own axioms.** l4v axiomatizes `irq_oracle_max_irq`,
  `kernel_data_refs` and the kernel initialisation. They become Lean
  axioms marked as seL4 assumptions, not receipt-backed. Items 30, 34.
- **Licences.** l4v's `lib/` is BSD-2-Clause; `spec/` and `proof/` are
  GPL-2.0-only, and so would be Lean modules generated from them. Item 29.
- **Isabelle2026.** seL4's Isabelle fork already has Isabelle2026 tags;
  the exporter does not support it yet.

## Work items

### S0: finish the first slice

The demo in `isabelle/`, `examples/`, `zk/` and `lean/` is not archived.
It stays as the end-to-end regression test, and its Pure files are the
parent of every HOL session. Items 7, 10 and 16 migrate it to the new
formats. Its state at the end of the first slice is kept by the git tag
`s0-first-slice` (item 1) and by the walkthrough page, whose links are
pinned to that commit.

- [ ] **1. README, status table and docs layout.** [S] [ready] Also tags
  the first slice as `s0-first-slice`. Plan:
  [plans/01-readme.md](plans/01-readme.md).
- [ ] **2. `docs/EMBEDDING_DECISIONS.md` skeleton.** [T] [ready] General
  rules G1 to G6 and the soundness rule of D3; an interpretation table
  (Isabelle type or constant, Lean counterpart, trusted or proved,
  alignment lemma); per-theory notes. Its first entries are the rules
  `lean.rs` applies today (`prop` to `Prop`, `⟹` to `→`, `⋀` to `∀`).
  Depends on 1. Done when the file exists, the README links it, and every
  rule `lean.rs` applies is in it.
- [ ] **3. Move to Isabelle2025-2.** [S] [ready] [you: install
  Isabelle2025-2] Re-register `isabelle_dedukti`, rebuild `ZK_Demo`,
  re-export Pure and the demo. If a `.dk` file changes, regenerate the
  policy, the receipt (about 35 minutes) and `Imported.lean`. Update the
  versions in `CLAUDE.md`. Depends on 1. Done when every script under
  "Reproduce" passes on 2025-2.
- [ ] **4. CI.** [S] [ready] A GitHub Actions workflow that runs the
  checker tests, builds the verifier and runs `lake build` (which verifies
  the committed receipt). No Isabelle and no proving in CI. Depends on 3.
  Done when the workflow passes on `main`.

### S1: HOL up to `Nat`

Shared, first:

- [ ] **5. Export `HOL_Groups_wp` and `HOL_Nat_wp`, count cycles.** [S]
  [ready] The sessions are defined in `isabelle_dedukti/examples/ROOT`;
  the exporter's `HOL.patch` is not needed (it touches `List` and later).
  Normalise, check natively, run the guest in execute mode. Record `.dk`
  size, native check time, guest memory, cycles and segments, and save the
  journal's body-less declarations for item 6. Large exports are not
  committed: they go to a gitignored directory and their hashes into the
  manifest (item 7); `examples/` keeps only small fixtures. Depends on 3.
  Done when the numbers are in `zk/README.md`.
- [ ] **6. HOL's axioms.** [S] [needs design] For HOL the body-less
  declarations are no longer a fixed list of 30. Classify them: HOL's base
  axioms, typedef axioms, overloaded instance definitions, class axioms,
  `axiomatization`. Decide how each kind is translated to Lean (for the
  translation lane) and what the guest and the policy check (for the
  proving lane), for example that a typedef axiom has the definitional
  shape. Depends on 5.
- [ ] **7. Theory interfaces and the manifest.** [S] [needs design] The
  interface of a theory (every declaration, definition and theorem
  statement, canonically printed) and its hash; `manifest.json`, one
  record per theory: stage, source file and hash, Isabelle version,
  parents, export (exporter commit, size, hash), interface hash, Lean
  module (translator commit, mapping-table hash, file hash), status, native
  check, receipt (file, hash, image ID, cycles, where it was proved, time,
  cost) and counts; the Lake check driven by the manifest. The build
  verifies every hash in the manifest and, for status `receipt`, the
  receipt itself, so the manifest cannot claim more than the files show.
  Pure and the demo are the first entries. Depends on 5.

Translation lane (T1):

- [ ] **8. Statements-only export.** [T] [needs design] A mode of
  `isabelle_dedukti` that writes statements and definitions without
  proofs, with the same names and encoding as the full export. Open: where
  our patch lives (a fork, or a contribution upstream). Depends on 3. Done
  when its statements equal those of the full export for `HOL_Groups_wp`
  and `HOL_Nat_wp`.
- [ ] **9. Translator v2.** [T] [needs design] The mapping table and the
  HOL rules of item 2: types and type variables, HOL's connectives and
  equality, opaque constants, definitions, type classes as predicates over
  explicit operations, the kinds of axiom of item 6. Depends on 2, 6. Done
  when every named theorem of `HOL_Groups_wp` translates and its module
  compiles.
- [ ] **10. Lean modules for HOL up to `Nat`.** [T] [ready after 7 to 9]
  One module per theory, status `translated`; beside each module a
  provenance file with one record per declaration: Isabelle and Lean
  names, kind, source position, hashes of the Dedukti and Lean statements,
  the embedding rules and mapping entries applied, status, and the
  Lambdapi cross-check result (item 12). Status is per declaration: a
  theorem is receipt-backed only if its statement is in the interface the
  receipt attests, so a theorem missing from the full export (for example
  one proved `by eval`) stays `translated`. Docstrings and the README
  status table are generated from these records. The axiom report. `lean/ZkIsabelle/Imported.lean` becomes the generated module of
  `ZK_Demo.Demo`, and `Demo.lean` stays as the usage example. Done when
  `lake build` passes and the report runs on a sample theorem.
- [ ] **11. Align `nat` with Lean `Nat`.** [T] [ready after 10] Prove in
  Lean that `Nat` and its operations satisfy the Isabelle definitions; the
  interpretation table moves those entries from trusted to proved.
- [ ] **12. Lambdapi cross-check.** [T] [ready after 10] [you: `opam
  install lambdapi`] Translate the same theories with `stt_lean` and
  compare with ours, names aside. Record every difference.
- [ ] **13. Docs page.** [T] [ready after 10] Overview, status, embedding
  rules and trust base, generated from the repository like the walkthrough
  and shared with the org.

Hand-over: S1 is translated when items 10 and 11 are done.

Proving lane (P1). Items 14 to 16 prepare the lane and can start any
time; item 17 starts at the hand-over.

- [ ] **14. Reproducible guest image ID.** [P] [ready] Build the guest
  with RISC Zero's Docker build, so anyone gets the same image ID. Done
  when two builds on different machines, or a clean container, give the
  same ID.
- [ ] **15. Measure proving speed on RunPod.** [P] [ready] [you: start one
  RTX 4090 or L40S pod on BAIF's account for about an hour] Build the host
  with CUDA, prove the Pure demo, record time and cost, and estimate the
  cost of S1 and of later stages. Done when the numbers are in
  `zk/README.md`.
- [ ] **16. Per-theory receipts.** [P] [needs design] The guest commits
  the theory's interface hash and its parents' interface hashes; the
  verifier links the chain; the policy of item 6. Depends on 6, 7. Done
  when it works on Pure and the demo as two theories.
- [ ] **17. Receipts for HOL up to `Nat`.** [P] [ready after 14 to 16
  and the hand-over] [you: approve the spending] Full export, native
  check, proving on RunPod. Statuses become `checked`, then `receipt`.
- [ ] **18. S1 review.** Update this document from the S1 measurements and
  split the S2 items.

### S2: HOL `Main`

- [ ] **19. Exporter reaches `Main`.** [E] [needs design] Why `List` and
  later are not exported (time, memory, size or specific constructs), and
  the fix: in the exporter, with term sharing in the output, or with
  Isabelle's new proof export that Makarius Wenzel is working on. Any
  contact with Deducteam goes through you. Starts during S1, after 3;
  blocks item 21 only.
- [ ] **20. Translate `Main`.** [T] Status `translated` for its 95
  theories; align `int`, `list`, `option`, `set` and products. Split at
  item 18.
- [ ] **21. Receipts for `Main`.** [P] Split at item 18.
- [ ] **22. S2 review.** Includes the choice between RunPod and Boundless
  for the later stages (D6).

### S3: `Word_Lib`

- [ ] **23. Translate `Word_Lib`.** [T] [needs design] Pin l4v to the
  manifest's commit; translate `Word_Lib`, the HOL-Library theories it and
  l4v use (`Word`, `Sublist`, `Prefix_Order`, `Monad_Syntax`,
  `Type_Length`, `Signed_Division`, `Rewrite`, `Numeral_Type`) and
  HOL-Eisbach; align `'a::len word` with `BitVec`.
- [ ] **24. Receipts for S3.** [P]
- [ ] **25. S3 review.**

### S4: l4v `Lib` and `Monads`

- [ ] **26. Translate `Lib` and `Monads`.** [T] Split at item 25.
- [ ] **27. Receipts for S4.** [P]
- [ ] **28. S4 review.**

### S5: seL4 RISCV64 specifications

- [ ] **29. Licences.** [S] [needs design] [you: decide] The licence of
  our code, and GPL-2.0-only for modules generated from l4v's `spec/` and
  `proof/`. Before anything generated from them is shared outside BAIF.
- [ ] **30. Oracles and assumptions.** [S] [needs design] Reprove
  `upto0_7_def` without `eval` (a local patch, or a pull request to l4v
  that you approve), so the proving lane can export it; mark
  `irq_oracle_max_irq` and other axiomatizations as seL4 assumptions in
  the translation lane.
- [ ] **31. Translate machine, `ExecSpec` and `ASpec`.** [T] Split at
  item 28.
- [ ] **32. Receipts for S5.** [P]
- [ ] **33. S5 review.**

### S6: seL4 RISCV64 proofs

- [ ] **34. Translate `AInvs`, `Refine`, the C parser and `CSpec`,
  `CRefine`.** [T] Split at item 33. The kernel initialisation axioms of
  `KernelInit_AI`, `KernelInit_R` and `Init_C` are seL4 assumptions.
- [ ] **35. Receipts for S6.** [P]

### Later, not scheduled

- Translation inside the guest, so the receipt also attests the Lean text.
- A stable interface for FVS and VeriLib (entry points, file locations,
  exit codes).
- Testing mapped Lean functions against Isabelle on sample values, before
  their alignment proofs exist.
