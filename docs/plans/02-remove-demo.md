# Item 2: remove the demo from `main` and reorganise the directories

Source: [docs/ROADMAP.md](../ROADMAP.md), item 2, decided on 2026-11-23:

- The demo is frozen on the branch `demo` and the tag `first-slice`, so
  `main` keeps only what the seL4 stages build on: Pure and the pipeline.
- The top level becomes `isabelle/`, `dedukti/`, `zk/`, `lean/` and
  `docs/`.

Repo: `Beneficial-AI-Foundation/zk-isabelle` (private), branch
`item-02-remove-demo` off `main` at a17aca4. The changes stay uncommitted
until they are approved. Then the two commits below are made, the branch is
fast-forwarded into `main`, and `main` is pushed.

## Decisions (confirmed 2026-11-24)

1. **No receipt on `main` until item 18.** Recommended: remove
   `zk/prove.sh`, `zk/verify.sh` and `zk/receipts/`, so `main` has no
   receipt until item 18 re-proves Pure in the per-theory format. The
   alternative is to prove a Pure receipt now (about 35 minutes on the
   CPU) and keep `prove.sh` and `verify.sh` on Pure. Item 18 replaces the
   receipt format anyway, and the current verifier would reject a Pure
   receipt for two reasons: `check_policy` requires at least one file
   after the prelude, and the verifier always translates the statement to
   Lean, which fails on `Pure.prop_const` until item 11. So that option
   would also have needed verifier changes.
2. **A committed broken Pure fixture.** Recommended:
   `dedukti/export-pure.sh` writes `dedukti/pure/broken/Pure.dk` (48 KB,
   the proof of `protectD` replaced by a proof of another statement, as
   the script already does in a temporary directory), and the checker
   tests and `zk/execute.sh` use it, as they used the demo's broken
   fixture. The alternative is to build the broken copy on the fly in each
   test and script.
3. **A Lake skeleton in `lean/`.** Recommended: keep `lakefile.lean`
   (the library only, without the `receiptCheck` target), `lean-toolchain`,
   `lake-manifest.json` and a root module `ZkIsabelle.lean` that holds only
   a comment, so `lake build` still runs and CI (item 6) has something to
   build. The alternative is to remove `lean/` until item 12.

All three recommended options were confirmed on 2026-11-24.

## Facts checked (`main` at c1e450a, 2026-11-23; still true at a17aca4)

- 62 tracked files. The demo's own files are 22:
  - `isabelle/ROOT`, `isabelle/Demo.thy`, `isabelle/check.sh`;
  - `examples/demo/ZK_Demo_Demo.dk`, `examples/demo/broken/ZK_Demo_Demo.dk`,
    `examples/export-demo.sh`;
  - `zk/prove.sh`, `zk/verify.sh`, and the 7 files of `zk/receipts/`
    (`image-id.txt`, the `imp_distrib` receipt, journal and statistics, and
    the same three for `other/proof_208`);
  - `lean/ZkIsabelle/Imported.lean`, `lean/ZkIsabelle/Demo.lean`,
    `lean/check-binding.sh`;
  - the 4 files of `docs/walkthrough/` (`build.sh`, `build_page.py`,
    `README.md`, `.gitignore`), which read the demo's files and receipts.
- What stays and mentions the demo:
  - `zk/checker/tests/fixtures.rs`: 5 tests; `demo_checks` and
    `broken_demo_fails` use `examples/demo/`; the other three use the
    constant `ZK_Demo_Demo.imp_distrib` or the name `Cheat.imp_distrib`.
  - `zk/execute.sh`: runs the guest on Pure plus the demo, and on the
    demo's broken fixture.
  - Doc comments that give `ZK_Demo_Demo.imp_distrib` as an example:
    `zk/core/src/lib.rs:18`, `zk/host/src/main.rs:45`,
    `zk/verifier/src/main.rs:45`.
  - `zk/verifier/src/lean.rs:336`: the unit test `imp_distrib`, which
    translates that statement as a string; it reads no file.
  - `lean/lakefile.lean`: the `receiptCheck` target runs the verifier on
    the demo receipt; `lean/ZkIsabelle.lean` imports `Imported` and `Demo`.
  - `zk/README.md` (sections "Execute mode", "Real receipt", "Verifier",
    "A second receipt"), `lean/README.md` (all of it),
    `isabelle/README.md` (all of it), `examples/README.md` (table row
    `demo/`, sections on `export-demo.sh` and "What the ZK_Demo export
    contains").
  - `README.md` (Documents table: `docs/walkthrough/`, `examples/`, and
    the descriptions of `isabelle/`, `zk/`, `lean/`), `CLAUDE.md` (layout,
    `examples/normalise.sh`, the risks section's demo numbers, the line on
    the first slice's check scripts), `docs/ROADMAP.md` (item 7 says
    `examples/` keeps only small fixtures), `docs/archive/first-slice.md`
    (says the files are also on `main` until item 2, and names
    `docs/walkthrough/build.sh`).
- `examples/export-pure.sh` already builds the broken Pure copy in a
  temporary directory: the proof of `protectD`,
  `:= equal_elim (prop_const A__var) A__var (prop_def A__var).`, becomes
  `:= reflexive STTfa.prop A__var.`, and `kocheck` reports
  `Unconvertible`. `protectD` is on line 52 of `Pure.dk` (166 lines).
- `zk/README.md` recorded Pure alone in execute mode, with the target
  `Pure.protectD`: 27,236,641 user cycles, 32 segments (2026-11-19).
  Remeasured on 2026-11-24: the same cycles and segments, 0.34 s.
- On the broken Pure copy (line 52 of `Pure.dk` changed), the guest
  panics with `check failed: Pure.dk: command 34: Typing(Unconvertible)`
  (measured 2026-11-24).
- `zk/policy/pure.json` names `examples/pure/` in its `description`. The
  verifier's `Policy` struct (`zk/verifier/src/main.rs`, lines 59 to 70)
  reads only `prelude`, `eta`, `declarations` and `rules`, so the
  description is not checked.
- Editing the example in the doc comment of `zk/core/src/lib.rs` (change
  5) changes the guest image ID from `1e2afb67…` to `42ce92e3…`;
  reverting the comment restores it (measured 2026-11-24). `main` holds no
  receipt after this item, so nothing is invalidated. Building the same
  source in a second checkout (another path) gave image ID `09623db8…`
  and 27,319,335 cycles instead of 27,236,641, so gate 3's cycle count
  holds for the main checkout only. Input for item 16.
- `check_policy` (`zk/verifier/src/main.rs`) requires at least one file
  after the prelude, and `run` translates the statement to Lean whether or
  not a Lean file is given. A receipt for Pure alone is therefore rejected
  (found in review).
- Two mentions of `examples/` name files outside this repository and stay:
  kontroli-rs's `examples/pure.dk` (`CLAUDE.md`) and
  `isabelle_dedukti/examples/ROOT` (roadmap item 7).
- `examples/normalise.sh` refers to no path in the repository.
- The `demo` branch and the tag `first-slice` point at 3808971; this item
  does not touch them.

## Scope

Commit 1 (remove the demo):

1. Delete the 22 files listed above.
2. `zk/checker/tests/fixtures.rs`: Pure-only tests with the target
   `Pure.protectD`:
   - `pure_checks` (was `demo_checks`): STTfa and Pure check; the journal
     lists the two files, 30 declarations and the 3 rules of STTfa, none
     type-checked; the statement is the canonical statement of `protectD`;
   - `broken_pure_fails` (was `broken_demo_fails`): STTfa with
     `pure/broken/Pure.dk` fails with `Unconvertible`;
   - `missing_theorem_fails`: a theorem that is not in Pure;
   - `declared_theorem_is_listed` and `file_names_must_be_plain`:
     unchanged in substance, with neutral names (`Cheat.claim`,
     `sub/Other.dk`).

   `zk/verifier/src/main.rs` gains unit tests for `check_policy` on an
   in-memory journal (added after review): it accepts the policy's own
   lists and rejects a declaration the policy leaves out
   (`Pure.equal_elim`), an extra declaration, an extra rewrite rule, a
   changed prelude hash, eta, and a journal with no file after the
   prelude. They keep the policy's negative cases under test while `main`
   holds no receipt.
3. `examples/export-pure.sh` writes the broken copy to
   `examples/pure/broken/Pure.dk` instead of a temporary directory, and
   still checks that `kocheck` rejects it.
4. `zk/execute.sh` runs the guest on Pure with the target `Pure.protectD`
   and on the broken Pure fixture, and checks the guest's panic message
   (`check failed: Pure.dk: command 34: Typing(Unconvertible)`).
5. Doc comments in `zk/core`, `zk/host` and `zk/verifier` give
   `Pure.protectD` as the example; the `lean.rs` test is renamed
   `nested_implications`, with the same statement. Each edit keeps its
   line count.
6. `lean/lakefile.lean` keeps the package and the default library, without
   `receiptCheck`; `lean/ZkIsabelle.lean` holds only a comment saying that
   the generated modules arrive with item 12.
7. Rewrite `isabelle/README.md` (what will live there from item 7; the
   demo's session and its ML check are on `demo`), `lean/README.md` (the
   skeleton; the binding returns with items 12 and 18; the demo's binding
   is on `demo`), `zk/README.md` (crates, what the guest does, execute mode
   on Pure with the measured numbers, the verifier; no receipt on `main`
   until item 18; the demo's receipt and its measurements are in
   `docs/archive/first-slice.md` and on `demo`), and `examples/README.md`
   (Pure only; the note on `sorry` kept, without the demo).
8. `docs/archive/first-slice.md`: drop the sentence about the files being
   on `main`, and link the walkthrough generator on the `demo` branch.
   `README.md`: the Documents table drops `docs/walkthrough/` and describes
   `isabelle/`, `examples/`, `zk/` and `lean/` as they now are, so that
   commit 1 passes gate 6 on its own. `README.md` and `CLAUDE.md`: trust
   item 5 says that the receipt binding is on `demo` and returns on `main`
   with items 12 and 18.

Commit 2 (rename and record):

9. `git mv examples dedukti`, and update every path: `export-pure.sh`,
   `zk/execute.sh`, `zk/checker/tests/fixtures.rs` (the fixture
   directory), the READMEs, `CLAUDE.md`, roadmap item 7, and the
   `description` text of `zk/policy/pure.json`.
10. `README.md`: the Documents row for `examples/` becomes `dedukti/`; the
    status table shows S0 at 2 of 6; the "Now" line names items 3 and 4,
    which are in different lanes and can run at the same time.
11. `CLAUDE.md`: the layout line; `dedukti/normalise.sh`; the risks
    section gives Pure's numbers and points to the archive for the demo's;
    the check scripts on `main` are `dedukti/export-pure.sh`,
    `zk/execute.sh` (which also runs the checker tests) and
    `(cd lean && lake build)`.
12. `docs/ROADMAP.md`: tick item 2.
13. This plan is updated in place with any refinement.

Out of scope: the dependency graph and `docs/graph/` (item 3); where large
exports go and the HOL sessions in `isabelle/` (item 7); reusing the
demo's ML check for oracles and proof terms (item 7, from `demo`);
receipts and the Lean binding (items 12 and 18); CI (item 6). No change to
the guest, host, verifier or checker code beyond doc comments and tests.

## Commits

1. **Remove the demo from main.** Changes 1 to 8, with paths still under
   `examples/`.
2. **Rename examples/ to dedukti/ and record item 2.** Changes 9 to 13.

Each commit passes gates 1 to 7; on commit 1, gate 5 leaves out the
term `examples/`, which commit 2 renames. Because everything stays uncommitted
until approval, the state after commit 1's changes is saved as a patch
while implementing, and commit 1 is made from it after `git apply --check`
against `main`, as in item 1.

## Interface

Frozen: the guest, host and verifier code (tests aside) and their
command-line interfaces; what `zk/policy/pure.json` checks (`prelude`, `eta`,
`declarations`, `rules`; only its `description` text changes);
`STTfa.dk` and `Pure.dk` byte for byte (the export is deterministic). Free: tests, scripts, READMEs, the Lake
skeleton.

## Stop conditions

- The 22 files are gone from `main`; `examples/` is now `dedukti/`, which
  holds `pure/STTfa.dk`, `pure/Pure.dk`, `pure/broken/Pure.dk`,
  `normalise.sh`, `export-pure.sh` and `README.md`.
- Nothing outside `docs/archive/`, `docs/plans/` and the text of roadmap
  item 2 names the demo's files, session or lemma.
- The checker tests, the Pure export and execute mode pass on Pure, and
  `lake build` builds the skeleton.
- The README and `CLAUDE.md` describe the new layout; item 2 is ticked.
- Every gate passes, and `main` on GitHub has both commits.

## Gates

1. `cargo test --release -p zk-checker` and `cargo test --release -p
   verifier` pass.
2. `./dedukti/export-pure.sh` passes; afterwards `git status` shows no
   change to `dedukti/pure/STTfa.dk` or `dedukti/pure/Pure.dk`, and a
   second run leaves `dedukti/pure/broken/Pure.dk` unchanged.
3. `./zk/execute.sh` passes; in the main checkout, its cycle count is the
   one written in `zk/README.md`.
4. `(cd lean && lake build)` passes, and the remaining Lean files contain
   no `sorry`, `axiom` or `native_decide`.
5. `git grep -n -i -E "ZK_Demo|imp_distrib|proof_208|isa_ZK|check-binding|Imported\.lean|export-demo|examples/"`
   matches only `docs/archive/`, `docs/plans/`, roadmap item 2, and the
   two files of other repositories named in the facts above
   (kontroli-rs's `examples/pure.dk`, `isabelle_dedukti/examples/ROOT`).
6. The link and path check of item 1, run on every tracked Markdown file:
   relative links and anchors resolve everywhere; backticked paths are
   checked except in `docs/archive/`, `docs/plans/01-readme.md` and this
   plan (they describe the demo as it was, or its removal) and the paths
   that roadmap item 2 names as removed.
7. No contraction and no em-dash in the changed Markdown files, no
   personal name, and no reference to files outside the repository.
8. `git diff --stat main` lists only the files in Scope.
9. `git ls-remote origin demo 'first-slice^{}'` still prints 3808971 for
   both.

## Reuse audit

- Broken Pure fixture: REUSE-AS-IS of the substitution that
  `export-pure.sh` already makes, written to a file instead of a
  temporary directory.
- Pure-only checker tests: EXTEND the existing tests in `fixtures.rs`; no
  new helper beyond `pure()`, which exists.
- `zk/execute.sh`: EXTEND, same structure with Pure as the target.
- READMEs: EXTEND; the demo's text moves to nowhere new, since the
  archive and the `demo` branch already hold it.
- Lake skeleton: EXTEND `lakefile.lean` by removing the target.
