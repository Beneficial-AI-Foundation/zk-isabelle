# CLAUDE.md

Guidance for Claude Code working on zk-isabelle. Read `README.md` for the idea and the flow diagram, and `docs/PLAN.md` for the full design: what the receipt commits to, how the Lean statement is bound to the receipt, the steps, and the unknowns to test first.

## Goal in one sentence

Produce a RISC Zero receipt showing that a Dedukti export of an Isabelle proof type-checks in Kontroli, and use that receipt to justify a Lean axiom stating the same theorem.

## Writing style

Write prose (docs, comments, commit messages) without contractions.

## Prerequisites

Install these on the machine before starting. Check each with the command shown.

| Tool | Purpose | Check |
| --- | --- | --- |
| Isabelle2025 | Builds the theory and records proof terms | `isabelle version` |
| `isabelle_dedukti` component (Deducteam) | Exports proof terms to Dedukti `.dk` | `isabelle components -l` lists it |
| Rust (rustup, stable) | Kontroli, host and guest | `cargo --version` |
| `kocheck` (`cargo install kocheck`) | Native Dedukti checker, used before the zkVM | `kocheck --help` |
| RISC Zero via `rzup` | zkVM toolchain and `cargo risczero` | `cargo risczero --version` |
| Lean 4 via `elan` | Lean side and Lake | `lake --version` |

Notes:

- `isabelle_dedukti` targets Isabelle2025. Use the exact Isabelle version its README names, and follow its README for registering the component and for the export commands.
- The `kontroli` crate on crates.io (0.4.0) is the library only, and it is `#![no_std]`, which is a good sign for running it as a zkVM guest. The `kocheck` binary is a separate crate.
- The kontroli-rs repository ships `examples/pure.dk`, which can be the first guest input before our own export works.

## Milestones

These follow the steps in `docs/PLAN.md`. Do them in order; each has a check that must pass before moving on. Keep each one small and commit when its check passes.

1. **Export Pure.** Run the `isabelle_dedukti` export on Pure.
   Done when: Pure's `.dk` (about 60K) checks with `kocheck` natively.
2. **Tiny session.** A session `ZK_Demo = Pure` with `options [export_theory,export_proofs,record_proofs=2]` and one lemma, `(A ⟹ B ⟹ C) ⟹ (A ⟹ B) ⟹ A ⟹ C`. Export it.
   Done when: its `.dk` checks natively, the lemma's constant is found in the output, and a deliberately broken copy is rejected. Keep both as test fixtures.
3. **Kontroli as guest.** A RISC Zero guest (SP1 is the alternative) that reads the `.dk` text as private input, checks it sequentially with the `kontroli` library, and commits the public output described in `docs/PLAN.md`: hashes of every input file, the theorem's name and canonical type, and the constants declared without a body.
   Done when: the guest runs in execute mode on Pure plus the demo, with its cycle count recorded, and fails on the broken fixture.
4. **Real receipt.** Prove on a machine with enough memory.
   Done when: a receipt verifies locally, and proving time and receipt size are recorded.
5. **Lean statement.** For Pure: `prop` to `Prop`, ⟹ to →, ⋀ to ∀, by hand or with a short script, in a Lake project under `lean/`.
   Done when: the Lean file with the axiom compiles.
6. **Binding.** A script or Lake step that verifies the receipt against the guest image ID and compares its statement with the one the axiom was generated from.
   Done when: changing one character of the axiom, or replacing the receipt, makes the build fail.
7. **Demo.** A small Lean corollary that uses the axiom.
   Done when: `#print axioms` lists only the Isabelle axiom and Lean's standard ones.

## Trust base

Because the proof is rechecked from the exported terms, the Isabelle kernel and the exporter's proof translation drop out of what must be trusted (a reading of the design, not yet tested). What remains:

1. The Dedukti encoding of Isabelle's logic (the Pure and HOL preludes) is faithful.
2. The exporter gives each theorem the statement Isabelle actually proved.
3. Kontroli, including its parser, checks correctly.
4. RISC Zero's proof system and verifier are sound, and the guest image ID matches the reviewed guest code.
5. The Dedukti to Lean statement translation preserves meaning.
6. Lean itself, with the axiom taken on trust.

## Open risks

- **The receipt must expose unproved declarations.** Dedukti accepts any declared symbol of type `prf P` with no body, so a file could simply declare the theorem. The journal must commit to every constant declared without a body, or the guest must check that list against a fixed allow-list. How the exporter represents a proved theorem is not yet confirmed, and it decides how this check is written.
- **Kontroli as a zkVM guest is untested.** The library is `no_std`, but its dependencies are untested for a guest target, and the parallel `kocheck` features (`-j`, `-c`) should not be used in the guest. Try it early, with `examples/pure.dk` if our export is not ready.
- **The exporter is untested on our setup.** Run it first, and check whether it rejects oracles such as `sorry` and `skip_proofs`.
- **Proof cost.** Pure at about 60K should be cheap; HOL Groups at about 12M is unmeasured. Keep the first milestones on Pure only.

## Repository conventions

- Default branch: `main`.
- Suggested layout once code exists: `isabelle/` (session and theories), `examples/` (exported `.dk` fixtures), `zk/` (RISC Zero host, guest and verifier), `lean/` (Lake project).
