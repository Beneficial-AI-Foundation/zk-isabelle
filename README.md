# zk-dedukti

Zero-knowledge proofs that an Isabelle proof checks.

## Goal

Export Isabelle proofs to Dedukti (`.dk` files, via the Deducteam
`isabelle_dedukti` component, which targets Isabelle2025), check them with
Kontroli (a Rust Dedukti checker) running as a guest program inside a zkVM
such as RISC Zero, and use the resulting receipt to justify stating the
theorem in Lean as an axiom. The receipt attests that the exported proof
type-checks, so the Lean side can rely on the statement without re-checking
the Isabelle proof.

## Status

Prototype setup. Nothing is built yet.
