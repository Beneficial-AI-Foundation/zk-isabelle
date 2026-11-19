# Walkthrough page

The page at https://claude.ai/artifact/2CzQW4BpC1DP2GC8C4xjVy shows how
zk-isabelle works and follows the demo lemma `imp_distrib` through every
file, from the Isabelle theory to the Lean axiom.

It is generated, not written by hand:

```bash
docs/walkthrough/build.sh    # writes docs/walkthrough/out/zk-isabelle-walkthrough.html
```

`build.sh` reruns the tools whose output the page quotes (the Isabelle
build log, the raw Pure export, `kocheck`, the guest in execute mode,
`zk/verify.sh` and `lean/check-binding.sh`), then runs `build_page.py`.
The generator reads every code panel from the repository or from those
outputs, checks each coloured row of the statement trace against its
source, and pins every GitHub link to the current commit. It fails if a
linked file has uncommitted changes, so commit and push before building.

The generated HTML is not committed (`out/` is ignored). To update the
published page, publish the new file to the same Artifact URL.
