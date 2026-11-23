# Isabelle session

`ZK_Demo` is a session based only on Pure, with one lemma, `imp_distrib`
in `Demo.thy` (step 2 of `docs/archive/PLAN.md`):

```
(PROP A ⟹ PROP B ⟹ PROP C) ⟹ (PROP A ⟹ PROP B) ⟹ PROP A ⟹ PROP C
```

The session is built with the options that `isabelle_dedukti` needs
(`export_theory`, `export_proofs`, `record_proofs = 2`), so the build
database holds the theory content and the full proof terms.

## Build and check

Requires Isabelle2025 with `isabelle` on the `PATH`.

```bash
./isabelle/check.sh
```

The script:

1. Builds `ZK_Demo`. An ML block in `Demo.thy` fails the build if
   `imp_distrib` depends on an oracle (this covers `sorry`) or if any node
   of its derivation has no recorded proof term.
2. Confirms that the build database exports the theory facts and the proof
   terms of `ZK_Demo.Demo`.
3. Builds two broken copies and confirms that both fail: one with the proof
   replaced by `sorry` (built with `quick_and_dirty`, so that only the ML
   check can stop it), and one built with `record_proofs = 0`.

To read what the ML block printed:

```bash
isabelle build_log -T ZK_Demo.Demo ZK_Demo
```

It prints the statement, the full proof term
`λ(H: A ⟹ B ⟹ C) (Ha: A ⟹ B) (Hb: A). H · Hb · (Ha · Hb)`, the theorems
the derivation passes through (`Pure.protectI` and `Pure.protectD` from the
Isar proof, plus unnamed intermediate nodes) and the Pure axioms it uses
(`Pure.symmetric`, `Pure.prop_def`, `Pure.equal_elim`).

Pure itself is built with `export_theory` and `export_proofs` for theory
`Pure` (see `$ISABELLE_HOME/src/Pure/ROOT`), so `Pure.protectI` and
`Pure.protectD` carry recorded proofs as well.

This covers the recording part of step 2. The export and the native check
are in `examples/export-demo.sh`.
