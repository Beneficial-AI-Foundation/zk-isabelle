# zk-dedukti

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
flowchart TD
    subgraph ISA["1. Isabelle"]
        A["Theory file (.thy)<br/>theorem and its proof"]
        B["isabelle_dedukti export<br/>proof terms to Dedukti"]
        C["Dedukti files (.dk)<br/>declarations, statement, proof"]
        A --> B --> C
    end

    subgraph ZK["2. Prover machine"]
        D["Host program<br/>passes the .dk files as private input"]
        subgraph G["zkVM guest (RISC Zero)"]
            E["Kontroli<br/>parse and type-check"]
            F["Commit public output<br/>hash of statement and the declarations it uses"]
            E -->|"checks"| F
        end
        H["Receipt<br/>public output + seal, bound to the guest image ID"]
        D --> E
        F --> H
    end

    subgraph VER["3. Verifier"]
        I["Verify the receipt<br/>against the expected image ID<br/>and the expected statement hash"]
    end

    subgraph LEAN["4. Lean"]
        J["Theorem statement in Lean<br/>introduced as an axiom"]
        K["Downstream Lean proofs<br/>use the axiom"]
        J --> K
    end

    C --> D
    H --> I
    I -->|"receipt is valid"| J
```

What travels between the steps:

| Step | Input | Output | Visibility |
| --- | --- | --- | --- |
| Isabelle export | Theory with a proof | `.dk` files | Private |
| zkVM guest | `.dk` files | Hash of the statement and its declarations | Output is public, input stays private |
| Verifier | Receipt, image ID, expected hash | Accept or reject | Public |
| Lean | Statement, backed by an accepted receipt | Axiom usable in Lean proofs | Public |

## What has to be trusted

The Lean axiom is only as sound as each link in the chain:

1. **Isabelle proof terms.** The exported terms come from Isabelle's proof term recording, not from the Isabelle kernel's own checks.
2. **The exporter.** `isabelle_dedukti` must translate Isabelle's logic faithfully into Dedukti.
3. **Kontroli.** Its parser and type checker must reject every ill-typed input.
4. **The zkVM.** The RISC Zero proof system must be sound, and the guest image ID must match the audited guest code.
5. **The statement translation.** The Lean statement must mean the same thing as the Isabelle statement whose hash the receipt commits to.

## Components

- [isabelle_dedukti](https://github.com/Deducteam/isabelle_dedukti): exports Isabelle proofs to Dedukti; targets Isabelle2025.
- [Kontroli](https://github.com/01mf02/kontroli-rs): a Dedukti checker written in Rust (crate `kontroli`).
- [RISC Zero](https://github.com/risc0/risc0): a zkVM that runs Rust guest programs and produces receipts.
- [Lean 4](https://lean-lang.org): where the statement is used.

## Status

Prototype setup. The next step is a minimal guest that runs Kontroli on a small hand-written `.dk` file.
