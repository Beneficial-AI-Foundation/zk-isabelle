import Lake
open Lake DSL

package «zk-isabelle»

/--
Verify the receipt in `../zk/receipts/` against the pinned guest image ID
and the policy, and check that `ZkIsabelle/Imported.lean` is exactly the
text the verifier generates from the receipt. The library needs this
target, so `lake build` fails if the receipt does not verify, if it is
replaced, or if the axiom text changes.
-/
target receiptCheck (pkg : NPackage _package.name) : Unit := Job.async do
  proc {
    cmd := "cargo"
    args := #["run", "--quiet", "--release", "-p", "verifier", "--",
      "--receipt", "receipts/imp_distrib.receipt",
      "--image-id", "receipts/image-id.txt",
      "--policy", "policy/pure.json",
      "--theorem", "ZK_Demo_Demo.imp_distrib",
      "--lean-file", (pkg.dir / "ZkIsabelle" / "Imported.lean").toString,
      "--lean-axiom", "isa_ZK_Demo_imp_distrib"]
    cwd := pkg.dir / ".." / "zk"
  }

@[default_target]
lean_lib ZkIsabelle where
  needs := #[receiptCheck]
