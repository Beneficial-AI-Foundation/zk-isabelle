# Dedukti fixtures

`.dk` files exported from Isabelle with `isabelle_dedukti`, normalised so
that `kocheck` accepts them. These are the files the zkVM guest will check.

| Directory | Content | Made by |
| --- | --- | --- |
| `pure/` | `STTfa.dk` (the prelude that encodes Isabelle's logic) and `Pure.dk` | `export-pure.sh` (step 1 of `docs/PLAN.md`) |

## Regenerate and check

```bash
./examples/export-pure.sh
```

The script exports Pure, normalises the files into `pure/`, checks them
with `kocheck`, and confirms that `kocheck` rejects a copy where the proof
of `protectD` is replaced by a proof of a different statement. The export
is deterministic, so a rerun leaves `pure/` unchanged.

Made with Isabelle2025, `isabelle_dedukti` at commit `925d138`
(2026-07-01) and `kocheck` 0.4.2. `kocheck` runs without `--eta`, which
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
  prelude is trusted (trust item 1 in `docs/PLAN.md`).
- `Pure.dk`: 123 theorems, each written as `thm name : statement := proof.`,
  so `kocheck` type-checks every proof body.
- Declarations without a body whose type is a proof (`Prf ...`): the eight
  Pure axioms `sort_constraint_def`, `reflexive`, `symmetric`,
  `transitive`, `equal_intr`, `equal_elim`, `abstract_rule` and
  `combination`. These are the candidates for the guest's allow-list.
- Other declarations without a body are types and term constants
  (`itself`, `dummy`, `proof`, `eq`, `type`, `dummy_pattern`,
  `sort_constraint`, and the proof term syntax `Appt`, `AppP`, `Abst`,
  `AbsP`, `Hyp`, `Oracle`, `PClass`, `MinProof`). Their types are of the
  form `El ...`, not `Prf ...`, so they prove nothing on their own.
