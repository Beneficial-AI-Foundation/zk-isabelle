# Lean side

A Lake project skeleton, so that `lake build` runs from the start:

| File | Content |
| --- | --- |
| `lakefile.lean` | The package and its default library `ZkIsabelle` |
| `lean-toolchain` | The Lean version, 4.28.0 |
| `ZkIsabelle.lean` | The root module, empty for now |

```bash
cd lean && lake build
```

What comes next, from `docs/ROADMAP.md`:

- **Item 12** generates one Lean module per Isabelle theory, each named
  theorem stated as a Lean axiom. The statements are translated by
  `zk/verifier/src/lean.rs` under the rules that item 4 records in
  `docs/EMBEDDING_DECISIONS.md`.
- **Item 18** brings back the binding: `lake build` verifies each theory's
  receipt and fails unless its Lean module is exactly the text the
  verifier generates from that receipt.

The first slice's Lean side (one axiom, its binding to the receipt, and
corollaries checked with `#print axioms`) is frozen on the branch `demo`;
its results are in `docs/archive/first-slice.md`.
