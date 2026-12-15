# CLAUDE.md

Guidance for Claude Code working on zk-isabelle. Read `README.md` for the idea, the flow and the status, `docs/ROADMAP.md` for the stages, decisions and work items, `docs/EMBEDDING_DECISIONS.md` for how an Isabelle statement becomes a Lean statement, and `docs/archive/PLAN.md` for the design of the first slice: what the receipt commits to and how the Lean statement is bound to the receipt.

## Goal in one sentence

Bring every theory of the seL4 proofs (l4v) into Lean, each Isabelle theorem a Lean axiom backed by a RISC Zero receipt showing that Kontroli checked the Dedukti export of its proof.

## Writing style

Write prose (docs, comments, commit messages) without contractions.

## Prerequisites

Install these on the machine before starting. Check each with the command shown.

| Tool | Purpose | Check |
| --- | --- | --- |
| Isabelle2025-2 | Builds the theory and records proof terms | `isabelle version` |
| `isabelle_dedukti` component (Deducteam) | Exports proof terms to Dedukti `.dk` | `isabelle components -l` lists it |
| Rust (rustup, stable) | Kontroli, host and guest | `cargo --version` |
| `kocheck` (`cargo install kocheck`) | Native Dedukti checker, used before the zkVM | `kocheck --help` |
| RISC Zero via `rzup` | zkVM toolchain and `cargo risczero` | `cargo risczero --version` |
| Lean 4 via `elan` | Lean side and Lake | `lake --version` |
| Python 3, `cpp` and `rsync` | The theory graph in `docs/graph/` (Python standard library only; `cpp` and `rsync` for l4v's design-spec translator) | `python3 --version`, `cpp --version`, `rsync --version` |
| A clone of [l4v](https://github.com/seL4/l4v) | The theory graph reads it at the commit pinned in `docs/graph/config.json` | `git -C <l4v> cat-file -e <pin>` |

Notes:

- Use Isabelle2025-2, the version seL4's verification manifest pins (decision D7 of `docs/ROADMAP.md`). The README of `isabelle_dedukti` still names Isabelle2025, but its master builds on Isabelle2025-2 and exports Pure byte for byte as on Isabelle2025, and HOL up to `Nat` with every emitted file accepted by `kocheck` (item 5; item 7 checks that no theorem is missing). Follow its README for registering the component and for the export commands. One checkout serves both versions, one at a time: each Isabelle rebuilds the component's jar (`lib/classes/dedukti.jar`) when the other built it last, so never run the two versions at the same time on that checkout; use a second checkout for that.
- The `kontroli` crate on crates.io (0.4.0) is the library only, and it is `#![no_std]`, which is a good sign for running it as a zkVM guest. The `kocheck` binary is a separate crate.
- The kontroli-rs repository ships `examples/pure.dk`, which can be the first guest input before our own export works.
- Versions in use (2026-12-15): Isabelle2025-2, `isabelle_dedukti` at `925d138`, Rust 1.94.1 for the host, `kocheck` 0.4.2 (`kontroli` 0.4.0), RISC Zero 3.1.0 (`rzup` 0.6.0 with the components `rust` 1.97.0, `cpp` 2024.1.5 and `r0vm` 3.1.0; crates `risc0-zkvm` 3.1.0 and `risc0-build` 3.0.7), Lean 4.28.0. CI pins the same versions (`.github/workflows/ci.yml`). l4v is pinned at `18e1416c5`, the commit seL4's verification manifest named on 2026-11-24 (`docs/graph/config.json`).
- `kocheck` does not accept the exporter's files as they are: `dedukti/normalise.sh` drops `#REQUIRE` lines and each module's own name prefix. The guest checks the normalised files.
- The exporter exits with status 0 even when it fails on a proof (for example one with `sorry`) and then leaves the theorem out, so always check that the target theorem is present.

## Work items

Work follows the numbered items of `docs/ROADMAP.md`, one at a time per lane (translation, proving, exporter). Each item gets a plan in `docs/plans/NN-<slug>.md`, written when it starts: a [ready] item is refined into its plan, a [needs design] item is planned first. Each item ends by updating the status table in `README.md` and ticking the item in `docs/ROADMAP.md`.

The seven milestones of the first slice are done. Their results are in `docs/archive/first-slice.md` and their design in `docs/archive/PLAN.md`; the first slice is frozen on the branch `demo`.

## Trust base

See the table in `docs/archive/PLAN.md` for reasons and mitigations.

Kontroli rechecks every proof from the exported terms, so the Isabelle kernel and the exporter's translation of proofs drop out of what must be trusted. Everything that fixes what the checked statement means remains trusted:

1. **The Dedukti encoding of Pure.** The prelude and theory signature the exporter emits fix what the constants and axioms mean; an extra or wrong axiom there breaks soundness. Mitigation: the receipt pins the prelude by hash; the guest commits the file hashes, the declarations without a body and the rewrite rules, and the verifier checks them against the reviewed policy.
2. **How the exporter states the theorem.** The exported Dedukti statement must mean the original Isabelle statement. Mitigation: review it by hand; the receipt commits to its canonical form.
3. **Kontroli, including its parser.** It must reject every ill-typed input. Mitigation: native `kocheck` runs and a broken fixture that must fail.
4. **The zkVM and its verifier.** RISC Zero must be sound. Mitigation: verify against a pinned guest image ID.
5. **The Lean statement translation and its binding to the receipt.** The Lean axiom must mean the Dedukti statement and be checked against this receipt. Mitigation: the rules and the reasons they are sound are recorded in `docs/EMBEDDING_DECISIONS.md`, and a change to a rule changes that file, the table in `lean.rs` and a unit test together; the binding step fails the build if either changes. The first slice has this step (on the branch `demo`); on `main`, `lake build` builds a library with no receipt check until items 12 and 18 bring the generated modules and their receipts back.

Lean itself is trusted as usual, with the axiom taken on trust.

## Risks and their status

- **The receipt must expose unproved declarations.** Dedukti accepts any declared symbol of type `prf P` with no body, so a file could simply declare the theorem. The journal must commit to every constant declared without a body, or the guest must check that list against a fixed allow-list. Status: handled. Theorems arrive as `thm name : statement := proof.`; the journal lists every declaration without a body and every rewrite rule, and the verifier checks both against `zk/policy/pure.json`.
- **Kontroli as a zkVM guest is untested.** The library is `no_std`, but its dependencies are untested for a guest target, and the parallel `kocheck` features (`-j`, `-c`) should not be used in the guest. Status: works. `kontroli` 0.4.0 builds unchanged for RISC Zero 3.1.0 and checks Pure in 27.2 million cycles.
- **The exporter on our setup.** Status: works on Isabelle2025-2 after normalisation for `kocheck`. It does not reject `sorry` cleanly: it exits with status 0 and leaves the theorem out, so the scripts and the guest check that the target theorem is present.
- **Proof cost.** Pure (48 KB of normalised `.dk`) is cheap; HOL up to `Groups` (10 MB of normalised `.dk` on Isabelle2025-2, item 5; the exporter's benchmark gives 12M) is unmeasured in the guest. Keep the first milestones on Pure only. Status: Pure alone costs 27.2 million guest cycles. The first slice (Pure plus one lemma, 28.2 million cycles) took 34.5 minutes of CPU proving; see `docs/archive/first-slice.md`. Groups remains unmeasured.

The risks of the seL4 stages are in `docs/ROADMAP.md`.

## Repository conventions

- Default branch: `main`.
- Layout: `.github/workflows/` (CI), `isabelle/` (the Isabelle sessions to export, from item 7), `dedukti/` (the Pure export, its broken copy and the export scripts), `zk/` (RISC Zero guest, host, verifier and policy), `lean/` (Lake project, a skeleton until item 12), `docs/` (`ROADMAP.md`, `EMBEDDING_DECISIONS.md`, `plans/`, `graph/`, `archive/`).
- The check scripts on `main` are `dedukti/export-pure.sh`, `zk/execute.sh` (which also runs the checker tests), `(cd lean && lake build)` and `docs/graph/build.sh <l4v clone> --check-isabelle`; run the ones a change touches before committing. CI (`.github/workflows/ci.yml`) runs on every push and pull request: `zk/execute.sh` with the guest built by the pinned RISC Zero toolchain, the verifier's tests (among them the check that `docs/EMBEDDING_DECISIONS.md` and the table in `lean.rs` agree), `lake build` and the theory graph's parser tests; it runs no Isabelle and no proving, and prints the image ID without checking it (item 16). The first slice's scripts are on the branch `demo`, listed in `docs/archive/first-slice.md`.
