# Dedukti fixtures

`.dk` files exported from Isabelle with `isabelle_dedukti`, normalised so
that `kocheck` accepts them. These are the files the zkVM guest checks.

| File | Content |
| --- | --- |
| `pure/STTfa.dk` | The prelude that encodes Isabelle's logic |
| `pure/Pure.dk` | Isabelle/Pure |
| `pure/broken/Pure.dk` | A copy of `Pure.dk` in which the proof of `protectD` is replaced by a proof of a different statement; every checker must reject it |
| `export-pure.sh` | Writes all three and checks them with `kocheck` |
| `normalise.sh` | Rewrites an exported file so that `kocheck` accepts it |

## Regenerate and check

```bash
./dedukti/export-pure.sh
```

The script exports Pure, normalises the files into `pure/`, and checks them
with `kocheck`. It then writes `pure/broken/Pure.dk`, in which the proof of
`protectD`, `equal_elim (prop_const A__var) A__var (prop_def A__var)`, is
replaced by `reflexive STTfa.prop A__var`, a proof of `A ≡ A` (Pure's
equality) instead of `Pure.prop A ⟹ A`, and confirms
that `kocheck` rejects it with `Unconvertible`. The checker tests in
`zk/checker/tests/` and `zk/execute.sh` use the same broken copy. The
export is deterministic, so a rerun leaves all three files unchanged.

Made with Isabelle2025-2, `isabelle_dedukti` at commit `925d138`
(2026-07-01) and `kocheck` 0.4.2. Isabelle2025 gives the same files, byte
for byte (roadmap item 5). `kocheck` runs without `--eta`, which
Pure does not need.

## Normalisation

`isabelle_dedukti` writes files for `dkcheck`. `normalise.sh` makes two
changes for `kocheck`, the same as `remove-requires.sh` in the
`isabelle_dedukti` repository:

1. It deletes `#REQUIRE` lines, which `kocheck` does not parse. The order
   of the files on the `kocheck` command line gives the dependency order
   instead: `STTfa.dk`, then `Pure.dk`.
2. It deletes a module's own prefix where it starts a name (`Pure.eq`
   becomes `eq` inside `Pure.dk`). `kocheck` wraps each file in a module
   named after the file, and a module cannot refer to its own symbols by
   their qualified name while it is being checked.

The exporter also writes `session_Pure.dk`, which holds only
`#REQUIRE Pure.` and is empty after normalisation, so it is not kept.

## What the Pure export contains

- `STTfa.dk`: the types `Set`, `arr`, `prop`, the connectives `imp` and
  `all`, and the definitions `El` and `Prf` with three rewrite rules.
  `kocheck` warns that the pattern variables of these rules carry no type
  annotations, so it does not check that the rules preserve types. The
  prelude is trusted (trust item 1 in `docs/archive/PLAN.md`).
- `Pure.dk`: 123 theorems, each written as `thm name : statement := proof.`,
  so `kocheck` type-checks every proof body.
- Declarations without a body whose type is a proof (`Prf ...`): the eight
  Pure axioms `sort_constraint_def`, `reflexive`, `symmetric`,
  `transitive`, `equal_intr`, `equal_elim`, `abstract_rule` and
  `combination`. They are in the policy `zk/policy/pure.json` that the verifier checks every receipt against.
- Other declarations without a body are types and term constants
  (`itself`, `dummy`, `proof`, `eq`, `type`, `dummy_pattern`,
  `sort_constraint`, and the proof term syntax `Appt`, `AppP`, `Abst`,
  `AbsP`, `Hyp`, `Oracle`, `PClass`, `MinProof`). Their types are of the
  form `El ...`, not `Prf ...`, so they prove nothing on their own.

## Proofs that use sorry

`isabelle_dedukti` does not reject a proof that uses `sorry` cleanly: it
crashes while decoding the proof, prints a stack trace, exits with status 0
and leaves the theorem out of the `.dk` file. Every export script must
therefore check that its target theorems are present with a proof body,
and the build should stop such proofs earlier (item 7).
