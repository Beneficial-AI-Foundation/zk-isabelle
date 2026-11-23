# Dedukti fixtures

`.dk` files exported from Isabelle with `isabelle_dedukti`, normalised so
that `kocheck` accepts them. These are the files the zkVM guest checks.

| Directory | Content | Made by |
| --- | --- | --- |
| `pure/` | `STTfa.dk` (the prelude that encodes Isabelle's logic) and `Pure.dk` | `export-pure.sh` (step 1 of `docs/archive/PLAN.md`) |
| `demo/` | `ZK_Demo_Demo.dk`, the theory `Demo` of the session `ZK_Demo` in `isabelle/`, and `broken/ZK_Demo_Demo.dk`, the same file with the proof of `imp_distrib` broken | `export-demo.sh` (step 2) |

## Regenerate and check

```bash
./examples/export-pure.sh
./examples/export-demo.sh
```

`export-pure.sh` exports Pure, normalises the files into `pure/`, checks
them with `kocheck`, and confirms that `kocheck` rejects a copy where the
proof of `protectD` is replaced by a proof of a different statement.
`export-demo.sh` builds and exports `ZK_Demo`, normalises the theory file
into `demo/`, checks it on top of `pure/`, confirms that `imp_distrib` is
present, and confirms that `kocheck` rejects `demo/broken/`. Both exports
are deterministic, so a rerun leaves the files unchanged.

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

## What the ZK_Demo export contains

- `demo/ZK_Demo_Demo.dk`: four theorems and nothing else (no types, constants
  or axioms). Three are unnamed intermediate theorems of the Isar proof
  (`proof_204`, `proof_206`, `proof_208`); the fourth is the lemma:

  ```
  thm imp_distrib (A__var : STTfa.El STTfa.prop) (B__var : STTfa.El STTfa.prop)
    (C__var : STTfa.El STTfa.prop) :
    STTfa.Prf (STTfa.imp (STTfa.imp A__var (STTfa.imp B__var C__var))
      (STTfa.imp (STTfa.imp A__var B__var) (STTfa.imp A__var C__var)))
    := ...
  ```

  The proofs refer to `Pure.prop_const` and to the unnamed Pure theorems
  `Pure.proof_14` and `Pure.proof_20` (the exporter names unnamed theorems
  after their serial number), so the file is checked after `STTfa.dk` and
  `Pure.dk`.
- `demo/broken/ZK_Demo_Demo.dk`: the proof of `imp_distrib` ends with
  `Hb__var Ha__var Ha__var` instead of `Hb__var Ha__var H__var`, passing a
  proof of `A ⟹ B` where a proof of `A ⟹ B ⟹ C` is expected. `kocheck`
  rejects it with `Unconvertible`.

## Proofs that use sorry

`isabelle_dedukti` does not reject a proof that uses `sorry` cleanly: it
crashes while decoding the proof, prints a stack trace, exits with status 0
and leaves the theorem out of the `.dk` file. `export-demo.sh` therefore
checks that `imp_distrib` is present with a proof body. The ML check in
`isabelle/Demo.thy` stops such a proof earlier, at build time.
