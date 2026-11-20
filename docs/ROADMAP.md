# zk-isabelle roadmap

*Last updated 2026-11-20.*

**Goal: every theory of the seL4 proofs (l4v) in Lean**, each Isabelle
theorem a Lean axiom backed by a RISC Zero receipt showing that Kontroli
checked its proof. The first slice, one Pure lemma from Isabelle to a Lean
axiom, is done; its plan is archived in
[archive/PLAN.md](archive/PLAN.md).

This document fixes the stages, the decisions and the ordered work items.
Where we are is in the status table of the [README](../README.md). Each
item gets an executable plan in [plans/](plans/) when it starts.

## How to run an item

- **[ready]**: run `/implement docs/ROADMAP.md item N`. The skill refines
  the item into `docs/plans/NN-<slug>.md`, asks for approval, then
  implements.
- **[needs design]**: first ask for a plan ("draft the plan for item N").
  The plan session researches, asks the open questions and writes
  `docs/plans/NN-<slug>.md`; then run `/implement` on that file.
- **[you]**: the item needs something only you can do (install software,
  rent a machine, approve a payment or a post). The item says what.
- Every item ends by updating the README status table and ticking the
  item here. The last item of every stage is a review that updates this
  document from what the stage measured.

## Decisions (2026-11-20)

| # | Decision |
| --- | --- |
| D1 | One receipt per Isabelle theory. Its journal commits the hash of the theory's interface (every declaration, definition and theorem statement, no proofs). A theory's guest takes its parents' interfaces as input and checks them against their receipts (RISC Zero composition), so a base theory is proved once and theories prove in parallel. One Lean module per theory, one axiom per named theorem. |
| D2 | Stages follow seL4's import path (below), RISCV64 only, the architecture of the Secure Stack. No maths track. |
| D3 | Shallow embedding with proved alignments, recorded in `docs/EMBEDDING_DECISIONS.md` (item 2). Isabelle constants become opaque Lean constants by default, and their defining equations come in as receipt-backed axioms. A constant or type is mapped to an existing Lean one (`nat` to `Nat`) only with a Lean proof that the Lean one satisfies the Isabelle definition. Example of the danger: Isabelle's `div` on `int` rounds down, Lean's `Int` division is Euclidean, so mapping one to the other would let Lean prove `False`. |
| D4 | Our Rust translator (`zk/verifier/src/lean.rs`), extended with a mapping table, produces the Lean text. Lambdapi `stt_lean` is a second, independent route used to cross-check it. Reasons: the Lake build regenerates every module on every build without an OCaml toolchain, and the same code can later run inside the guest. |
| D5 | The repository stays private. The docs site is an org-shared claude.ai page generated from the repository; GitHub Pages from a private repository on the Team plan would be public. |
| D6 | Proving: execute-mode cycle counts first (free), then one rented GPU to measure speed, then Boundless (RISC Zero's prover market) or rented GPUs, chosen from the measurement. No hardware purchase. |
| D7 | Isabelle2025-2, the version seL4's verification manifest pins, with l4v pinned to the manifest's commit. The exporter's master branch supports 2025-2, not 2026. |
| D8 | Translate first, prove later (below). The Lean files do not change when a receipt arrives; receipt details go into `manifest.json`. |

## Stages

| Stage | Scope | Done when |
| --- | --- | --- |
| S0 | Pure demo: one lemma, one receipt, one Lean axiom | The lemma is a Lean axiom bound to its receipt (done 2026-11-19), and items 1 to 4 are done |
| S1 | HOL up to `Nat` (13 theories; the exporter handles it today) | Every named theorem of HOL up to `Nat` is a Lean axiom with a receipt; `nat` is aligned with Lean `Nat` |
| S2 | HOL `Main` (95 theories, 82 beyond S1) | The same for `Main`; `int`, `list`, `option`, `set`, products aligned |
| S3 | `Word_Lib` (l4v's copy of the AFP entry), the 8 HOL-Library theories l4v uses, HOL-Eisbach | The same; `'a::len word` aligned with Lean `BitVec` |
| S4 | l4v `Lib` and `Monads` | The same; the nondeterministic state monad and its Hoare logic in Lean |
| S5 | seL4 RISCV64 specifications: machine, `ExecSpec`, `ASpec` | The same; seL4's own axioms marked as assumptions |
| S6 | seL4 RISCV64 proofs: `AInvs`, `Refine`, then the C parser, `CSpec`, `CRefine` | The same for seL4's top-level theorems |

Every stage sits on the one before: every l4v session builds on HOL
`Main`, `Lib` builds on `Word_Lib` and `Monads`, the specifications on
`Lib`, the proofs on the specifications.

## Three tracks

- **Translation** (cheap, runs ahead): a statements-only export of each
  theory (no proof terms needed) is translated to a Lean module. Status
  `translated`.
- **Attestation** (expensive, follows): the full export passes the native
  check (status `checked`), then the guest proves it (status `receipt`).
- **Exporter**: `isabelle_dedukti` has a statements-only mode added, is
  made to reach `Main`, and is made to produce smaller files. This gates S2
  and everything after, so it starts during S1.

The Lake build regenerates every module from its theory's interface and
compares it with the file on disk; for a `receipt` theory it also verifies
the receipt and the interface hash. An axiom report lists, for a Lean
theorem, which Isabelle theorems it uses and their status, and which are
seL4 assumptions.

## Known risks

- **The exporter has never reached `Main`.** It stops after
  `Set_Interval`; `List` builds with proofs but is not exported. Item 18.
- **Size.** Exported proofs grow faster than the theories: about 2 KB of
  `.dk` per Isabelle line for `Groups`, 17 KB up to `Set_Interval`. RISCV64
  l4v plus `Main` is about 550,000 lines, so a weak extrapolation gives
  9 to 55 GB of `.dk` and 5×10¹² to 3×10¹³ guest cycles. Items 6, 7, 18.
- **Guest memory.** The guest holds every checked file in memory; 106 MB
  for `Nat` is untested. Item 6.
- **One oracle on the RISCV64 path.** `spec/machine/RISCV64/MachineOps.thy`
  proves `upto0_7_def` `by eval` (the code generator's oracle), so nothing
  that depends on it can be exported until it is reproved. Item 27.
- **seL4's own axioms.** l4v axiomatizes `irq_oracle_max_irq`,
  `kernel_data_refs` and the kernel initialisation. They become Lean
  axioms marked as seL4 assumptions, not receipt-backed. Items 27, 30.
- **Licences.** l4v's `lib/` is BSD-2-Clause; `spec/` and `proof/` are
  GPL-2.0-only, and so would be Lean modules generated from them. Item 26.
- **Isabelle2026.** seL4's Isabelle fork already has Isabelle2026 tags;
  the exporter does not support it yet.

## Work items

### S0: finish the first slice

- [ ] **1. README, status table and docs layout.** [ready] Plan:
  [plans/01-readme.md](plans/01-readme.md).
- [ ] **2. `docs/EMBEDDING_DECISIONS.md` skeleton.** [ready] General rules
  G1 to G6 and the soundness rule of D3; an interpretation table (Isabelle
  type or constant, Lean counterpart, trusted or proved, alignment lemma);
  per-theory notes. Its first entries are the rules `lean.rs` applies
  today (`prop` to `Prop`, `⟹` to `→`, `⋀` to `∀`). Depends on 1. Done
  when the file exists, the README links it, and every rule `lean.rs`
  applies is in it.
- [ ] **3. Move to Isabelle2025-2.** [ready] [you: install Isabelle2025-2]
  Re-register `isabelle_dedukti`, rebuild `ZK_Demo`, re-export Pure and
  the demo. If a `.dk` file changes, regenerate the policy, the receipt
  (about 35 minutes) and `Imported.lean`. Update the versions in
  `CLAUDE.md`. Depends on 1. Done when every script under "Reproduce"
  passes on 2025-2.
- [ ] **4. CI.** [ready] A GitHub Actions workflow that runs the checker
  tests, builds the verifier and runs `lake build` (which verifies the
  committed receipt). No Isabelle and no proving in CI. Depends on 3. Done
  when the workflow passes on `main`.

### S1: HOL up to `Nat`

- [ ] **5. Reproducible guest image ID.** [ready] Build the guest with
  RISC Zero's Docker build, so anyone gets the same image ID. Done when
  two builds on different machines, or a clean container, give the same
  ID, before any receipt of item 14.
- [ ] **6. Export `HOL_Groups_wp` and `HOL_Nat_wp`, count cycles.** [ready]
  The sessions are defined in `isabelle_dedukti/examples/ROOT`; the
  exporter's `HOL.patch` is not needed (it touches `List` and later). Normalise, check natively, run the
  guest in execute mode. Record `.dk` size, native check time, guest
  memory, cycles and segments, and save the journal's body-less
  declarations for item 8. Depends on 3. Done when the numbers are in
  `zk/README.md`.
- [ ] **7. Measure GPU proving speed.** [ready] [you: rent one RTX 4090 or
  L40S for about an hour] Build the host with CUDA, prove the Pure demo,
  record time and cost, and estimate S1's cost on rented GPUs and on
  Boundless. Done when the estimate is recorded and D6's choice is made.
- [ ] **8. Policy for HOL's axioms.** [needs design] For HOL the body-less
  declarations are no longer a fixed list of 30. Classify them: HOL's base
  axioms, typedef axioms, overloaded instance definitions, class axioms,
  other. Decide what the guest checks (for example that a typedef axiom has
  the definitional shape) and what the policy lists. Depends on 6.
- [ ] **9. Per-theory receipts and interfaces.** [needs design] D1 and D8:
  the interface format and hash, the journal of a theory, how a guest
  checks its parents' receipts, `manifest.json` with the three statuses,
  and the Lake check driven by the manifest. Depends on 6. Done when the
  design is approved and implemented on Pure plus the demo as two theories.
- [ ] **10. Statements-only export.** [needs design] A mode of
  `isabelle_dedukti` that writes statements and definitions without
  proofs, with the same names and encoding as the full export. Open: where
  our patch lives (a fork, or a contribution upstream). Depends on 3. Done
  when its statements equal those of the full export for `HOL_Groups_wp`
  and `HOL_Nat_wp`.
- [ ] **11. Translator v2.** [needs design] The mapping table and the HOL
  rules of item 2: types and type variables, HOL's connectives and
  equality, opaque constants, definitions, type classes as predicates over
  explicit operations. Depends on 2, 8. Done when every named theorem of
  `HOL_Groups_wp` translates and its module compiles.
- [ ] **12. Lean modules for HOL up to `Nat`.** [ready after 9 to 11] One
  module per theory, status `translated`; a provenance record per
  declaration (theory, kind, source position, hashes, status); the axiom
  report. Done when `lake build` passes and the report runs on a sample
  theorem.
- [ ] **13. Align `nat` with Lean `Nat`.** [ready after 12] Prove in Lean
  that `Nat` and its operations satisfy the Isabelle definitions; the
  interpretation table moves those entries from trusted to proved.
- [ ] **14. Receipts for HOL up to `Nat`.** [ready after 5, 7, 9] [you:
  approve the spending] Prove every theory; statuses become `receipt`.
- [ ] **15. Lambdapi cross-check.** [ready after 12] [you: `opam install
  lambdapi`] Translate the same theories with `stt_lean` and compare with
  ours, names aside. Record every difference.
- [ ] **16. Docs page.** [ready after 12] Overview, status, embedding
  rules and trust base, generated from the repository like the walkthrough
  and shared with the org.
- [ ] **17. S1 review.** Update this document from the S1 measurements and
  split the S2 items.

### S2: HOL `Main`

- [ ] **18. Exporter reaches `Main`.** [needs design] Why `List` and later
  are not exported (time, memory, size or specific constructs), and the
  fix: in the exporter, with term sharing in the output, or with Isabelle's
  new proof export that Makarius Wenzel is working on. Any contact with
  Deducteam goes through you. Starts during S1, after 3.
- [ ] **19. Translate `Main`.** Status `translated` for its 95 theories;
  align `int`, `list`, `option`, `set` and products. Split at item 17.
- [ ] **20. Receipts for `Main`.** Split at item 17.
- [ ] **21. S2 review.**

### S3: `Word_Lib`

- [ ] **22. Translate `Word_Lib`.** [needs design] Pin l4v to the
  manifest's commit; translate `Word_Lib`, the HOL-Library theories it and
  l4v use (`Word`, `Sublist`, `Prefix_Order`, `Monad_Syntax`,
  `Type_Length`, `Signed_Division`, `Rewrite`, `Numeral_Type`) and
  HOL-Eisbach; align `'a::len word` with `BitVec`.
- [ ] **23. Receipts for S3.**
- [ ] **24. S3 review.**

### S4: l4v `Lib` and `Monads`

- [ ] **25. Translate and prove `Lib` and `Monads`.** Split at item 24.

### S5: seL4 RISCV64 specifications

- [ ] **26. Licences.** [needs design] [you: decide] The licence of our
  code, and GPL-2.0-only for modules generated from l4v's `spec/` and
  `proof/`. Before anything generated from them is shared outside BAIF.
- [ ] **27. Oracles and assumptions.** [needs design] Reprove
  `upto0_7_def` without `eval` (a local patch, or a pull request to l4v
  that you approve); mark `irq_oracle_max_irq` and other axiomatizations
  as seL4 assumptions.
- [ ] **28. Translate and prove machine, `ExecSpec` and `ASpec`.** Split
  at item 24.
- [ ] **29. S5 review.**

### S6: seL4 RISCV64 proofs

- [ ] **30. `AInvs`, `Refine`, the C parser and `CSpec`, `CRefine`.**
  Split at item 29. The kernel initialisation axioms of `KernelInit_AI`,
  `KernelInit_R` and `Init_C` are seL4 assumptions.

### Later, not scheduled

- Translation inside the guest, so the receipt also attests the Lean text.
- A stable interface for FVS and VeriLib (entry points, file locations,
  exit codes).
- Testing mapped Lean functions against Isabelle on sample values, before
  their alignment proofs exist.
