# zk-isabelle

**Zero-knowledge proofs that an Isabelle proof type-checks, so that Lean can use the theorem without re-checking the proof.**

> Status: prototype setup. Nothing is built yet.

## Idea

An Isabelle proof is exported to Dedukti, a small proof format based on the
λΠ-calculus modulo rewriting. A Dedukti checker, [Kontroli](https://github.com/01mf02/kontroli-rs),
runs as a guest program inside a zkVM such as [RISC Zero](https://risczero.com).
The guest type-checks the exported proof and commits a hash of the theorem
statement to its public output. The zkVM produces a receipt: a succinct proof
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
        D["Kontroli<br/>type-checks"] --> E["Commits hash<br/>of statement"]
    end
    subgraph S3["3. Receipt"]
        direction TB
        F["Public output<br/>and seal"] --> G["Bound to<br/>guest image ID"]
    end
    subgraph S4["4. Verifier"]
        direction TB
        H["Checks<br/>the receipt"] --> I["Checks image ID<br/>and hash"]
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
| zkVM guest | `.dk` files | Hash of the statement and its declarations | Output is public, input stays private |
| Verifier | Receipt, image ID, expected hash | Accept or reject | Public |
| Lean | Statement, backed by an accepted receipt | Axiom usable in Lean proofs | Public |

## What has to be trusted

Because the proof is rechecked from the exported terms, the Isabelle kernel and the exporter's proof translation drop out of what must be trusted. What remains:

1. **The Dedukti encoding of Isabelle's logic.** The Pure and HOL preludes must be faithful.
2. **The exported statement.** The exporter must give each theorem the statement Isabelle actually proved.
3. **Kontroli.** Its parser and type checker must reject every ill-typed input.
4. **The zkVM.** The RISC Zero proof system must be sound, and the guest image ID must match the reviewed guest code.
5. **The statement translation.** The Lean statement must mean the same thing as the Dedukti statement the receipt commits to.

See [docs/PLAN.md](docs/PLAN.md) for the full plan, including what the receipt commits to and the unknowns to test first.

## Components

- [isabelle_dedukti](https://github.com/Deducteam/isabelle_dedukti): exports Isabelle proofs to Dedukti; targets Isabelle2025.
- [Kontroli](https://github.com/01mf02/kontroli-rs): a Dedukti checker written in Rust (crate `kontroli`).
- [RISC Zero](https://github.com/risc0/risc0): a zkVM that runs Rust guest programs and produces receipts.
- [Lean 4](https://lean-lang.org): where the statement is used.

## Status

Prototype setup. The first step is exporting Pure to Dedukti and checking it natively; see [docs/PLAN.md](docs/PLAN.md).
