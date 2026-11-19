# zk-isabelle

**Zero-knowledge proofs that an Isabelle proof type-checks, so that Lean can use the theorem without re-checking the proof.**

> Status: all 7 steps of the first slice done: an Isabelle/Pure lemma, checked by Kontroli inside RISC Zero, used in Lean as an axiom that `lake build` accepts only with the receipt.

**Walkthrough page:** [zk-isabelle walkthrough](https://claude.ai/artifact/2CzQW4BpC1DP2GC8C4xjVy) follows the demo lemma through every file, from the Isabelle theory to the Lean axiom, with the real file contents, hashes and check results.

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
5. **The Lean statement translation and its binding to the receipt.** The Lean axiom must mean the Dedukti statement and be checked against this receipt. Mitigation: the binding step fails the build if either changes.

See [docs/PLAN.md](docs/PLAN.md) for the full plan, including what the receipt commits to and the unknowns to test first.

## Components

- [isabelle_dedukti](https://github.com/Deducteam/isabelle_dedukti): exports Isabelle proofs to Dedukti; targets Isabelle2025.
- [Kontroli](https://github.com/01mf02/kontroli-rs): a Dedukti checker written in Rust (crate `kontroli`).
- [RISC Zero](https://github.com/risc0/risc0): a zkVM that runs Rust guest programs and produces receipts.
- [Lean 4](https://lean-lang.org): where the statement is used.

## Status

The first slice of [docs/PLAN.md](docs/PLAN.md) is done, on one lemma of a
session whose parent is Pure:

```
imp_distrib: (PROP A ⟹ PROP B ⟹ PROP C) ⟹ (PROP A ⟹ PROP B) ⟹ PROP A ⟹ PROP C
```

| Step | Where | Check | Result |
| --- | --- | --- | --- |
| 1. Export Pure | [examples/](examples/) | `examples/export-pure.sh` | `Pure.dk` (48 KB) checks with `kocheck` |
| 2. Tiny session | [isabelle/](isabelle/), [examples/](examples/) | `isabelle/check.sh`, `examples/export-demo.sh` | proof term recorded; export checks; broken copy rejected |
| 3. Kontroli as guest | [zk/](zk/) | `zk/execute.sh` | 28.2 million cycles in execute mode; broken copy makes the guest panic |
| 4. Real receipt | [zk/receipts/](zk/receipts/) | `zk/prove.sh`, `zk/verify.sh` | 232 KB succinct receipt, 34.5 minutes on a 24-core CPU |
| 5. Lean statement | [lean/](lean/) | `lake build` | `axiom isa_ZK_Demo_imp_distrib : ∀ (A B C : Prop), (A → B → C) → (A → B) → A → C` |
| 6. Binding | [lean/lakefile.lean](lean/lakefile.lean) | `lean/check-binding.sh` | the build fails if one character of the axiom or the receipt changes |
| 7. Demo | [lean/ZkIsabelle/Demo.lean](lean/ZkIsabelle/Demo.lean) | `lake build` | `#print axioms` lists only the Isabelle axiom and Lean's standard ones |

Findings along the way are recorded under "Unknowns to test first" in
[docs/PLAN.md](docs/PLAN.md). The next stage (a HOL lemma, an automatic
statement translator, translation inside the guest) is listed there too.

## Reproduce

Needs the tools in [CLAUDE.md](CLAUDE.md). Each script stops at the first
failure.

```bash
./isabelle/check.sh          # build ZK_Demo with recorded proof terms
./examples/export-pure.sh    # export Pure, check with kocheck
./examples/export-demo.sh    # export ZK_Demo, check with kocheck
./zk/execute.sh              # run the guest in the RISC Zero executor
./zk/prove.sh                # prove for real (about 35 minutes on a CPU)
./zk/verify.sh               # verify the receipt, reject tampered variants
(cd lean && lake build)      # verify the receipt, then build the Lean side
./lean/check-binding.sh      # confirm the build fails when anything changes
```
