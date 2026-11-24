import Lake
open Lake DSL

package «zk-isabelle»

/--
The Lean side of the pipeline. The generated modules, one per Isabelle
theory, arrive with roadmap item 12, and the check that binds them to their
receipts with item 18.
-/
@[default_target]
lean_lib ZkIsabelle
