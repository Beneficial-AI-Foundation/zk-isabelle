# zk-isabelle

**Zero-knowledge proofs that an Isabelle proof type-checks, so that Lean can use the theorem without re-checking the proof.**

## Goal

Every theory of the seL4 proofs ([l4v](https://github.com/seL4/l4v)) in
Lean, each Isabelle theorem a Lean axiom backed by a RISC Zero receipt
showing that Kontroli checked its proof. The first slice is done: an
Isabelle/Pure lemma, checked by Kontroli inside RISC Zero, used in Lean as
an axiom that `lake build` accepts only with the receipt. Its results,
walkthrough page and reproduction steps are in
[docs/archive/first-slice.md](docs/archive/first-slice.md), and the demo
is frozen on the branch `demo`. The stages, decisions and work items are
in [docs/ROADMAP.md](docs/ROADMAP.md).

## Status

**Now:** items 3 and 4 of [S0](docs/ROADMAP.md#s0-setup), which are in
different lanes and can run at the same time: the theory dependency graph
(item 3, which needs the choice of the S6 sessions) and the
`docs/EMBEDDING_DECISIONS.md` skeleton with the fix for non-empty type
variables (item 4). Then the move to Isabelle2025-2 (item 5, which waits
for Isabelle2025-2 to be installed) and CI (item 6).

| Stage | Scope | Items done | Theories translated | Checked | Receipt |
| --- | --- | --- | --- | --- | --- |
| Demo | First slice, archived on the branch `demo` | done | 1 of 1 | 1 of 1 | 1 of 1 |
| S0 | Setup: prepare the repository for S1 | 2 of 6 | | | |
| S1 | HOL up to `Nat` | 0 of 14 | 0 of 14 | 0 of 14 | 0 of 14 |
| S2 | HOL `Main` | 0 of 4 | 0 of 82 | 0 of 82 | 0 of 82 |
| S3 | `Word_Lib` | 0 of 3 | counted in item 3 | | |
| S4 | l4v `Basics`, `Eisbach_Tools`, `ML_Utils`, `Monads`, `Lib` | 0 of 3 | counted in item 3 | | |
| S5 | seL4 RISCV64 specifications | 0 of 5 | counted in item 3 | | |
| S6 | seL4 RISCV64 proofs | 0 of 2 | counted in item 3 | | |

"Theories translated" is the progress of the translation lane, "Checked"
and "Receipt" that of the proving lane; a theory counts in a column only
when all its named theorems have that status, as defined in the
[roadmap](docs/ROADMAP.md#stages). The table is updated by hand until it
is generated from `manifest.json` (item 12).

## Idea

An Isabelle proof is exported to Dedukti, a small proof format based on the
λΠ-calculus modulo rewriting. A Dedukti checker, [Kontroli](https://github.com/01mf02/kontroli-rs),
runs as a guest program inside a zkVM such as [RISC Zero](https://risczero.com).
The guest type-checks the exported proof and commits the theorem statement,
the hashes of the checked files and every unproved declaration to its public
output. The zkVM produces a receipt: a succinct proof
that this exact guest program ran to completion on some input and produced that
output.

Anyone can then verify the receipt without seeing or re-checking the proof. On
the Lean side, the theorem statement is introduced as an axiom, and that axiom
is accepted on the strength of the verified receipt instead of a Lean proof.

## Flow

```mermaid
flowchart LR
    subgraph S1["1. Isabelle"]
        direction TB
        A["Theory file<br/>(.thy)"] --> B["isabelle_dedukti<br/>export"] --> C["Proof in<br/>Dedukti (.dk)"]
    end
    subgraph S2["2. zkVM guest"]
        direction TB
        D["Kontroli<br/>type-checks"] --> E["Commits statement,<br/>file hashes, axioms"]
    end
    subgraph S3["3. Receipt"]
        direction TB
        F["Public output<br/>and seal"] --> G["Bound to<br/>guest image ID"]
    end
    subgraph S4["4. Verifier"]
        direction TB
        H["Checks<br/>the receipt"] --> I["Checks image ID,<br/>policy, theorem"]
    end
    subgraph S5["5. Lean"]
        direction TB
        J["Statement<br/>as axiom"] --> K["Used in<br/>Lean proofs"]
    end
    S1 -->|"private input"| S2
    S2 --> S3
    S3 --> S4
    S4 -->|"valid"| S5
```

What travels between the steps:

| Step | Input | Output | Visibility |
| --- | --- | --- | --- |
| Isabelle export | Theory with a proof | `.dk` files | Private |
| zkVM guest | `.dk` files | File hashes, the statement, unproved declarations and rewrite rules | Output is public, input stays private |
| Verifier | Receipt, image ID, policy, expected theorem | Accept or reject | Public |
| Lean | Statement, backed by an accepted receipt | Axiom usable in Lean proofs | Public |

## What has to be trusted

Kontroli rechecks every proof from the exported terms, so the Isabelle kernel and the exporter's translation of proofs drop out of what must be trusted. Everything that fixes what the checked statement means remains trusted:

1. **The Dedukti encoding of Pure.** The prelude and theory signature the exporter emits fix what the constants and axioms mean; an extra or wrong axiom there breaks soundness. Mitigation: the receipt commits to the hash of every checked file and to every constant without a body and every rewrite rule; the verifier checks them against a reviewed policy (`zk/policy/pure.json`).
2. **How the exporter states the theorem.** The exported Dedukti statement must mean the original Isabelle statement. Mitigation: review it by hand; the receipt commits to its canonical form.
3. **Kontroli, including its parser.** It must reject every ill-typed input. Mitigation: native `kocheck` runs and a broken fixture that must fail.
4. **The zkVM and its verifier.** RISC Zero must be sound. Mitigation: verify against a pinned guest image ID. That ID is not yet reproducible across machines, because the guest is not built with RISC Zero's Docker build.
5. **The Lean statement translation and its binding to the receipt.** The Lean axiom must mean the Dedukti statement and be checked against this receipt. Mitigation: the binding step fails the build if either changes. The first slice has this step (on the branch `demo`); on `main`, `lake build` builds a library with no receipt check until items 12 and 18 bring the generated modules and their receipts back.

For HOL and seL4 the policy and the embedding rules grow: see decisions D1 and D3 in the [roadmap](docs/ROADMAP.md#decisions-2026-11-20).

See [docs/archive/PLAN.md](docs/archive/PLAN.md) for the design of the first slice, including what the receipt commits to and the unknowns tested first.

## Documents

| Where | Content |
| --- | --- |
| [docs/ROADMAP.md](docs/ROADMAP.md) | Goal, decisions, stages, lanes, risks and the numbered work items |
| [docs/plans/](docs/plans/) | One plan per work item, written when the item starts |
| [docs/archive/first-slice.md](docs/archive/first-slice.md) | Results of the first slice, its walkthrough page and how to reproduce it |
| [docs/archive/PLAN.md](docs/archive/PLAN.md) | Design and steps of the first slice |
| [isabelle/](isabelle/README.md) | The Isabelle sessions to export, from item 7 |
| [dedukti/](dedukti/README.md) | The Pure export (`STTfa.dk`, `Pure.dk`), its broken copy and the export scripts |
| [zk/](zk/README.md) | The RISC Zero guest, host, verifier and policy |
| [lean/](lean/README.md) | The Lake project, a skeleton until item 12 |

## Components

- [isabelle_dedukti](https://github.com/Deducteam/isabelle_dedukti): exports Isabelle proofs to Dedukti; targets Isabelle2025.
- [Kontroli](https://github.com/01mf02/kontroli-rs): a Dedukti checker written in Rust (crate `kontroli`).
- [RISC Zero](https://github.com/risc0/risc0): a zkVM that runs Rust guest programs and produces receipts.
- [Lean 4](https://lean-lang.org): where the statement is used.
