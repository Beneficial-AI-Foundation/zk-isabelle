# CLAUDE.md

Guidance for Claude Code working on zk-isabelle. Read `README.md` first for the idea and the flow diagram.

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
| `kocheck` (from the kontroli-rs repository) | Native Dedukti checker, used before the zkVM | `kocheck --help` |
| RISC Zero via `rzup` | zkVM toolchain and `cargo risczero` | `cargo risczero --version` |
| Lean 4 via `elan` | Lean side and Lake | `lake --version` |

Notes:

- `isabelle_dedukti` targets Isabelle2025. Use the exact Isabelle version its README names, and follow its README for registering the component and for the export commands.
- The `kontroli` crate on crates.io (0.4.0) is the library only, and it is `#![no_std]`, which is a good sign for running it as a zkVM guest. The `kocheck` binary lives in the kontroli-rs repository.

## Milestones

Do these in order. Each milestone has a check that must pass before moving on. Keep each one small and commit when its check passes.

1. **Tiny Isabelle session with full proof terms.**
   A session based only on `Pure` (no HOL) with one short lemma, built with proof term recording switched on.
   Done when: `isabelle build` succeeds for the session and the lemma's proof term is recorded (not an oracle or `sorry`).

2. **Export to Dedukti.**
   Run the `isabelle_dedukti` export on that session.
   Done when: `.dk` files exist under `examples/` (or similar) and contain the lemma's statement and proof.

3. **Check natively with kocheck.**
   Done when: `kocheck` accepts the exported `.dk` files, and rejects a copy where the proof term has been deliberately broken. Keep both files as test fixtures.

4. **RISC Zero guest wrapping Kontroli.**
   A guest program that reads the `.dk` content as private input, parses and type-checks it with the `kontroli` library, and commits to the journal a hash of the theorem statement together with the declarations it depends on. The host program reads the files and feeds them to the guest.
   Done when: the host produces a receipt for the good fixture in dev mode and then with real proving, and the guest fails (no receipt) on the broken fixture. Record the cycle count.

5. **Verify the receipt.**
   A small verifier binary that takes a receipt, the expected guest image ID and the expected statement hash.
   Done when: it accepts the receipt from milestone 4, and rejects it with a wrong image ID or a wrong hash.

6. **Lean side.**
   A Lake project where the theorem statement is stated in Lean and introduced as an `axiom`, plus a Lake check (a script or custom target) that runs the verifier from milestone 5 on the committed receipt and fails if it does not verify.
   Done when: `lake build` succeeds with a valid receipt and fails when the receipt file is replaced or corrupted.

## Trust base

The Lean axiom is only as sound as each of these:

1. Isabelle's recorded proof terms.
2. The `isabelle_dedukti` translation of Isabelle's logic into Dedukti.
3. Kontroli, including its parser.
4. RISC Zero's proof system, and the match between the guest image ID and the reviewed guest code.
5. The hand translation of the statement from Isabelle to Lean.

## Open risks

- **Kontroli as a zkVM guest is untested.** The library is `no_std`, but it may still need an allocator, may use features that do not suit the guest, or may cost too many cycles on real exports. Check this early, in milestone 4, with the smallest fixture.
- **The receipt must expose unproved declarations.** A `.dk` file can declare constants with no definition, which act as axioms. If the journal only hashed the final statement, a prover could add a false axiom and still get a receipt. The journal must commit to every declaration without a definition (or to a hash of an agreed list of them), and the verifier must check that list against what is expected for Pure or HOL.
- **Export size.** Proof terms from anything beyond Pure can be very large. Keep the first milestones on Pure only.

## Repository conventions

- Default branch: `main`.
- Suggested layout once code exists: `isabelle/` (session and theories), `examples/` (exported `.dk` fixtures), `zk/` (RISC Zero host, guest and verifier), `lean/` (Lake project).
