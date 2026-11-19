# zk-isabelle

**Zero-knowledge proofs that an Isabelle proof type-checks, so that Lean can use the theorem without re-checking the proof.**

> Status: all 7 steps of the first slice done: an Isabelle/Pure lemma, checked by Kontroli inside RISC Zero, used in Lean as an axiom that `lake build` accepts only with the receipt.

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

Kontroli rechecks every proof from the exported terms, so the Isabelle kernel and the exporter's translation of proofs drop out of what must be trusted. Everything that fixes what the checked statement means remains trusted:

1. **The Dedukti encoding of Pure.** The prelude and theory signature the exporter emits fix what the constants and axioms mean; an extra or wrong axiom there breaks soundness. Mitigation: the receipt pins the prelude by hash, and the guest checks the constants without a body against a fixed allow-list.
2. **How the exporter states the theorem.** The exported Dedukti statement must mean the original Isabelle statement. Mitigation: review it by hand; the receipt commits to its canonical form.
3. **Kontroli, including its parser.** It must reject every ill-typed input. Mitigation: native `kocheck` runs and a broken fixture that must fail.
4. **The zkVM and its verifier.** RISC Zero must be sound. Mitigation: verify against a pinned guest image ID.
5. **The Lean statement translation and its binding to the receipt.** The Lean axiom must mean the Dedukti statement and be checked against this receipt. Mitigation: the binding step fails the build if either changes.

See [docs/PLAN.md](docs/PLAN.md) for the full plan, including what the receipt commits to and the unknowns to test first.

## Components

- [isabelle_dedukti](https://github.com/Deducteam/isabelle_dedukti): exports Isabelle proofs to Dedukti; targets Isabelle2025.
- [Kontroli](https://github.com/01mf02/kontroli-rs): a Dedukti checker written in Rust (crate `kontroli`).
- [RISC Zero](https://github.com/risc0/risc0): a zkVM that runs Rust guest programs and produces receipts.
- [Lean 4](https://lean-lang.org): where the statement is used.

## Status

Steps 1 and 2 of [docs/PLAN.md](docs/PLAN.md) are done: Pure and the session `ZK_Demo` (one lemma, in [isabelle/](isabelle/)) are exported to Dedukti, and `kocheck` accepts the exports and rejects copies with a broken proof (see [examples/](examples/)). Step 3 is done too: Kontroli runs as a RISC Zero guest and checks Pure plus the demo in 28.2 million cycles (see [zk/](zk/)). Step 4 is done: a real succinct receipt (232 KB, 34.5 minutes of CPU proving) verifies against the pinned image ID and the policy for Pure. Step 5 is done: the verifier translates the statement in the receipt into the Lean axiom `∀ (A B C : Prop), (A → B → C) → (A → B) → A → C` (see [lean/](lean/)). Step 6 is done: `lake build` verifies the receipt and fails if the axiom or the receipt changes. Step 7 is done: Lean corollaries use the axiom, and `#print axioms` lists only the Isabelle axiom and Lean's standard ones. The next stage is in [docs/PLAN.md](docs/PLAN.md).
