# Isabelle sessions

From roadmap item 7, this directory holds the Isabelle side of the
pipeline: the session definitions used to build HOL theories with recorded
proof terms, so that `isabelle_dedukti` can export them.

A session is built for export with the options `export_theory`,
`export_proofs` and `record_proofs = 2`, so the build database holds the
theory content and the full proof terms. Pure, the parent of every HOL
session, is built by Isabelle itself with `export_theory` and
`export_proofs` (see `$ISABELLE_HOME/src/Pure/ROOT`); its export is in
`examples/pure/`.

The first slice's session, with its ML check that fails the build if a
theorem depends on an oracle (this covers `sorry`) or lacks a recorded
proof term, is frozen on the branch `demo` (see
`docs/archive/first-slice.md`). Item 7 reuses that check.
