# Item 5: Move to Isabelle2025-2

Source: [docs/ROADMAP.md](../ROADMAP.md), item 5, and decision D7:
Isabelle2025-2 is the version seL4's verification manifest pins. l4v is
already pinned at `18e1416c5`, the commit that manifest `05d4186b` named on
2026-11-24 (item 3); this item keeps that pin.

- Re-register `isabelle_dedukti` with Isabelle2025-2 and re-export Pure.
  If a `.dk` file changes, regenerate the Pure policy.
- Regenerate the theory graph on Isabelle2025-2 (`pins.isabelle` in
  `docs/graph/config.json`).
- Update the versions in `CLAUDE.md` and wherever the repository names
  the Isabelle version it uses.

Repo: `Beneficial-AI-Foundation/zk-isabelle` (private), branch
`item-05-isabelle2025-2` off `main` at eddd5f2. The changes stay
uncommitted until they are approved. Then one commit is made, the branch is
fast-forwarded into `main`, and `main` is pushed.

## Decisions (confirmed 2026-12-15)

1. **`isabelle` on the PATH becomes Isabelle2025-2.** Recommended:
   repoint the link `isabelle` in `~/.local/bin` to Isabelle2025-2, and add
   a link `isabelle2025` to the old version, which stays installed as a
   fallback. Every script of the repository calls `isabelle` from the
   PATH, so nothing else has to change. The alternative is to keep
   `isabelle` on Isabelle2025 and call Isabelle2025-2 by its full path,
   which every script and command in the documentation would then have
   to name. Already done: Isabelle2025-2 is installed in
   `~/Isabelle2025-2`, with the link `isabelle2025-2`.
2. **One checkout of the exporter serves both versions.** Recommended:
   register the existing `isabelle_dedukti` checkout with Isabelle2025-2
   (`isabelle components -u`, which writes only to
   `~/.isabelle/Isabelle2025-2/etc/components`). The component's jar
   (`lib/classes/dedukti.jar`) is shared, but every Isabelle tool runs
   `scala_build` first and rebuilds the jar when the Isabelle it runs
   under has changed (the jar's requirements include
   `ISABELLE_SCALA_JAR`), so switching back costs a 5-second rebuild and
   no manual step. The alternative is a second checkout per version.
3. **The theory graph page is republished.** Recommended: publish the
   regenerated page as a new version of the
   [theory graph page](https://claude.ai/artifact/1ibvN77antNXQvJh6q5x2r),
   so the page, the README and `graph.json` show the same counts. This
   updates a published page, so it waits for a separate go after the
   commit. The alternative is to leave the page on Isabelle2025
   until the next change of the graph.

All three recommended options were confirmed on 2026-12-15. Checked again
that day: seL4's verification manifest still pins `isabelle` at
`refs/tags/Isabelle2025-2`, and the exporter's master is still `925d138`.

## Facts checked (`main` at eddd5f2, 2026-11-24)

All checks ran with Isabelle2025-2 against scratch copies, with Isabelle's
user directory moved to a scratch directory (`USER_HOME`), so nothing in
the repository or in `~/.isabelle` changed.

- **The release.** Isabelle2025-2 is an official release (the tag
  `Isabelle2025-2` of the Isabelle repository, mirrored in `seL4/isabelle`,
  is dated 2026-01-17; Isabelle2025-1 is from 2025-12-16, Isabelle2026
  from 2026-10-19). Installed: `~/Isabelle2025-2/bin/isabelle version`
  prints `Isabelle2025-2`.
- **The exporter builds.** `isabelle_dedukti` at `925d138` (its master)
  registers with Isabelle2025-2, and `isabelle scala_build` compiles it in
  about 5 seconds. Its README and CI still name Isabelle2025 only.
- **Pure is unchanged.** `isabelle dedukti_generate -k Pure` on
  Isabelle2025-2, normalised with `dedukti/normalise.sh`, gives `STTfa.dk`
  and `Pure.dk` byte for byte equal to `dedukti/pure/`, and `kocheck`
  accepts them. So the policy's hashes, the broken fixture, the checker
  tests, the guest input, the image ID (`42ce92e3…`) and the cycle count
  (27,236,641) do not change.
- **HOL up to `Groups` and `Nat` export.** Rerun on 2026-12-15 (see
  refinement R4): the exporter's example sessions `HOL_Groups_wp` and
  `HOL_Nat_wp` (`examples/ROOT`) build in 15 and 49 seconds, and
  `isabelle dedukti_generate -k -r -d <exporter>/examples -D <out>
  HOL_Nat_wp`, with `STTfa.dk` copied into `<out>` first, exports both in
  Dedukti format in 56 seconds (`-k` selects Dedukti, `-r` the ancestor
  sessions). After
  `normalise.sh`, `kocheck` accepts:
  - `HOL_Groups_wp`: 8 files (`STTfa`, `Pure`, the orphan file,
    `HOL_Try0`, `Tools_Code_Generator`, `HOL_HOL`, `HOL_Orderings`,
    `HOL_Groups`), 10.0 MB, 4,297 `thm` commands, in 0.54 seconds;
  - `HOL_Nat_wp`, all of S1: 19 files, 118 MB, 15,916 `thm` commands, the orphan
    files included, in 6.8 seconds with 162 MB of memory.

  So the exporter's master produces a file for every theory of S1 on
  Isabelle2025-2, and every file it emits passes `kocheck`, as decision
  D7 assumed; item 7 starts on a working export. This does not show that
  the export is complete: the exporter exits with status 0 and leaves a
  theorem out when its proof fails, and its "proofs removed" count only
  reports lemmas merged into the theorems that use them. Item 7 checks
  that every named theorem of the exported theories is present.
- **The theory graph.** With `pins.isabelle` set to `Isabelle2025-2`,
  `docs/graph/build.sh <l4v-checkout> --check-isabelle` passes in 40 seconds, and
  Isabelle's own import graph agrees with ours. The graph gains two
  theories of Isabelle2025-2's HOL:
  - `HOL.Try0` (22 lines, S1), now imported by `HOL.HOL`;
  - `HOL.Try0_HOL` (71 lines, S2), imported by `HOL.Sledgehammer`.

  No theory changes stage, and 40 line counts change. The counts become:

  | Stage | Theories | Lines | Needed by the S6 sessions |
  | --- | --- | --- | --- |
  | S1 | 14 → 15 | 17,698 → 17,872 | 14 → 15 |
  | S2 | 82 → 83 | 74,000 → 75,654 | 82 → 83 |
  | S3 | 67 | 26,713 → 26,911 | 62 |
  | S4, S5, S6 | 145, 117, 377 | unchanged | 104, 115, 377 |
  | All | 802 → 804 | 536,919 → 538,945 | 754 → 756 |

  Of the 427 theories of S1 to S5, the S6 sessions need 379 (was 377 of
  425). HOL `Main` is 98 theories (97 of the session HOL and
  `Tools.Code_Generator`), 83 of them beyond S1. `graph.json` holds 833
  theories (was 831).
- **Where the version is named.** `CLAUDE.md` (the prerequisites table,
  the note on the exporter's version, the versions in use, the risk on
  the exporter), `README.md` (the component list),
  `dedukti/README.md` ("Made with Isabelle2025"),
  `dedukti/export-pure.sh` (its header), `zk/policy/pure.json` (its
  description), `docs/graph/config.json` (`pins.isabelle`) and the
  generated README section. The archive, the plans of items 1 to 4 and
  the `demo` branch describe what was done on Isabelle2025 and stay as
  they are.
- **The policy's description is not part of any hash.** `pure.json` is
  read by the verifier, and its unit tests include it
  (`include_str!`); the guest never reads it.
- **Hand-written counts** that the regenerated graph changes:
  `README.md` (the status table: S1 `0 of 14`, S2 `0 of 82`), and
  `docs/ROADMAP.md` (the stage table's S1 and S2 rows, the sentence
  "Of the 425 theories of S1 to S5, the chosen S6 sessions need 377",
  the Size risk's "802 theories of S1 to S6 have 536,919 lines", and
  item 22's "its 95 theories").

## Refinements (2026-12-15, during implementation)

- **R1. Dates.** The decisions were confirmed, and the gates run, on
  2026-12-15: the versions in use in `CLAUDE.md` and the roadmap's "Last
  updated" line carry that date.
- **R2. The fallback of decision 2 is tested.** After the exporter was
  built under Isabelle2025-2, `isabelle2025 dedukti_generate -k Pure`
  rebuilt the shared jar by itself (its hash changed) and gave `STTfa.dk`
  and `Pure.dk` byte for byte equal to `dedukti/pure/`; the next run of
  `export-pure.sh` under Isabelle2025-2 rebuilt the jar again. The two
  versions are never run at the same time with the shared checkout. Gate
  1 includes this run.
- **R3. Item 18's example.** On Isabelle2025-2, `HOL.HOL` imports
  `Try0` before `Tools.Code_Generator` (`imports Pure Try0
  Tools.Code_Generator`), so the roadmap's "the 63-line theory that HOL
  imports first" becomes "a 63-line theory that HOL imports directly".
  `Tools.Code_Generator` stays the example: `Try0` holds only ML code, so
  its export has no logical declaration (only section comments).
- **R4. The S1 export is rerun.** The probes of 2026-11-24 ran in a
  scratch directory that has since been cleared, so the export of HOL up
  to `Nat` was rerun on 2026-12-15, with its logs kept for the review;
  the facts above give the new figures. `CLAUDE.md` relies on them.
- **R5. Gate 5 covers every count derived from the graph,** not only the
  ones listed in scope items 5 and 7: the S1 row of the stage table
  ("15 theories, counting `Tools.Code_Generator`") and item 18's
  "63-line theory" (still 63 lines) are checked too. The size estimates
  (the roadmap's Size and Guest memory risks, with `Nat` at 106 MB, and
  the Proof cost risk of `CLAUDE.md`, with `Groups` at about 12M) belong
  to item 7, which measures them, and are left as they are.
- **R6. The page stays for later.** Scope item 9 is not part of this
  implementation; it waits for the commit and a separate go.
- **R7. Changes from the review (2026-12-15).** Both reviewers approved
  with edits. The changes:
  - the export of S1 is described as every theory file emitted and every
    emitted file accepted by `kocheck`, with its counts as `thm`
    commands; completeness is not claimed, and roadmap item 7 now checks
    that every named theorem is present;
  - the exact `dedukti_generate` invocation is recorded;
  - gate 2 also runs `export-pure.sh` from a scratch copy of `dedukti/`
    and compares the three outputs with the committed fixtures (2b);
  - gate 3 also checks that the policy equals the one at eddd5f2 in every
    field but its description (3b);
  - gate 4 also checks that every Isabelle theory file the graph counts
    equals the file at the tag `Isabelle2025-2` of `seL4/isabelle` (4b);
  - gate 5 also checks the plan's per-stage rows, the 40 changed line
    counts, the two new theories, the theories of the session HOL, that
    no theory changes stage, and the HOL-Library theories that items 25
    and 28 and the S3 row of the stage table name;
  - gate 8 covers untracked files;
  - the roadmap's Size risk states the rates behind its extrapolation
    (17 to 100 KB per line, about 560 cycles per byte as for Pure); its
    Guest memory risk and the Proof cost risk of `CLAUDE.md` use the
    sizes measured here, with the exporter's benchmark figures attributed;
  - item 25 lists the eight HOL-Library theories the graph puts in S3,
    and the S3 row of the stage table refers to it (`Monad_Syntax` is in
    S4, now named in item 28; `Rewrite` is not in the graph); the stage
    definition gives a theory without named theorems, such as
    `HOL.Try0`, a status;
  - `CLAUDE.md` says the shared exporter checkout serves one Isabelle at a
    time;
  - the plan names the manifest of 2026-11-24 for the l4v pin and uses
    `<l4v-checkout>` in its commands.

## Scope

1. **Environment (outside the repository), decisions 1 and 2:**
   - `~/.local/bin/isabelle` points to `~/Isabelle2025-2/bin/isabelle`,
     and `~/.local/bin/isabelle2025` to `~/Isabelle2025/bin/isabelle`;
   - `isabelle components -u <isabelle_dedukti>` and
     `isabelle scala_build` under Isabelle2025-2.
2. **`dedukti/`:** run `dedukti/export-pure.sh`; it must leave
   `dedukti/pure/` unchanged. The header of `export-pure.sh` and the
   "Made with" line of `dedukti/README.md` name Isabelle2025-2 and say
   that Isabelle2025 gives the same files.
3. **`zk/policy/pure.json`:** the description names Isabelle2025-2 (and
   that Isabelle2025 gives the same files). Nothing else changes.
4. **`docs/graph/`:** `pins.isabelle` becomes `Isabelle2025-2` (one line);
   `build.sh <l4v-checkout> --check-isabelle` regenerates `graph.json` and the
   README section.
5. **`README.md`:** S0 is at 5 of 6; the "Now" line names item 6 (CI);
   the status table says `0 of 15` for S1 and `0 of 83` for S2; the
   component list says the exporter's README names Isabelle2025 and that
   we run it on Isabelle2025-2 (D7).
6. **`CLAUDE.md`:** the prerequisites row is Isabelle2025-2; the note
   "Use the exact Isabelle version its README names" is replaced by the
   rule of D7 (Isabelle2025-2, which the exporter's master supports for
   Pure and HOL up to `Nat`, item 5); the versions in use are dated
   2026-12-15 and name Isabelle2025-2; the exporter risk says it works on
   Isabelle2025-2.
7. **`docs/ROADMAP.md`:** item 5 is ticked, with a link to this plan; the
   stage table's S1 row says 15 theories and S2 "98 theories, 83 beyond
   S1"; "Of the 427 theories of S1 to S5, the chosen S6 sessions need
   379"; the Size risk says 804 theories and 538,945 lines; item 22 says
   "Status `translated` for the 83 theories of S2" (its "95" counted the
   HOL session's theories on Isabelle2025, a number the stage table does
   not use).
8. **This plan**, updated in place with any refinement.
9. **The page** (decision 3): after the commit and a separate go,
   republish `docs/graph/out/theory-graph.html` to the same page.

Out of scope:
- exporting or measuring HOL (item 7), `HOL.patch`, which item 7 does
  not need;
- the `demo` branch and the archive, which stay on Isabelle2025;
- moving the l4v pin (the manifest of 2026-11-24 already pins
  Isabelle2025-2; the manifest checked on 2026-12-15 names a later l4v
  commit, `2de043e20`, and still pins Isabelle2025-2);
- Isabelle2026, which the exporter does not support yet.

## Commits

1. **Move to Isabelle2025-2.** Changes 2 to 8.

## Interface

- **Frozen:** the `.dk` files in `dedukti/pure/` and the broken fixture
  (byte for byte); every hash and declaration of `zk/policy/pure.json`;
  all code in `zk/`, so the image ID stays `42ce92e3…` with 27,236,641
  cycles; the schema of `graph.json`; the l4v pin.
- **Changed on purpose:** the graph's data and every count derived from
  it; the version named in the documentation.
- **Free:** the wording around the version.

## Stop conditions

Done when:

- `isabelle version` prints `Isabelle2025-2` and the exporter is
  registered with it;
- `export-pure.sh`, the checker tests and execute mode pass on
  Isabelle2025-2, with `dedukti/pure/` unchanged;
- the theory graph is regenerated with `pins.isabelle` =
  `Isabelle2025-2`, and the Isabelle check passes;
- every hand-written count matches the graph, and item 5 is ticked.

## Gates

1. **Environment.** `isabelle version` prints `Isabelle2025-2`;
   `isabelle components -l` lists `isabelle_dedukti`;
   `isabelle2025 version` prints `Isabelle2025`, and
   `isabelle2025 dedukti_generate -k Pure` to a scratch directory gives
   files equal to `dedukti/pure/` (R2).
2. **Pure.** `dedukti/export-pure.sh` passes, and
   `git status --short dedukti/pure` is empty. (2b) The same script, run
   from a scratch copy of `dedukti/`, writes three files equal to the
   committed fixtures.
3. **Checker and guest.** `zk/execute.sh` passes (it runs the checker
   tests): image ID `42ce92e3…`, 27,236,641 cycles. `cargo test -p
   verifier` passes with the edited policy description. (3b) The policy
   equals the one at eddd5f2 in every field but `description`.
4. **Graph.** `docs/graph/build.sh <l4v-checkout> --check-isabelle`
   passes, and a second run leaves the tree unchanged (determinism).
   (4b) Every Isabelle theory file the graph counts has the git blob hash
   of the same file at the tag `Isabelle2025-2` of `seL4/isabelle`.
5. **Counts.** A script reads `graph.json` and checks every hand-written
   count derived from the graph against it (R5).
6. **Docs.** The link and path check of items 2 to 4 passes on every
   Markdown file.
7. **Prose.** New prose has no contractions, no em-dashes and no
   absolute local paths.
8. **Scope.** The changed and the untracked files
   (`git diff --name-only main` and
   `git ls-files --others --exclude-standard`) are only
   `dedukti/README.md`, `dedukti/export-pure.sh`, `zk/policy/pure.json`,
   files under `docs/`, `README.md` and `CLAUDE.md`.

## Reuse audit

- **Moving the graph to a new Isabelle:** the procedure in
  `docs/graph/README.md` ("Moving to a new Isabelle version is the
  same"), REUSE-AS-IS.
- **`dedukti/export-pure.sh`, `zk/execute.sh`, `docs/graph/build.sh`:**
  REUSE-AS-IS; no script changes beyond the header comment.
- **The link and path check** of items 2 to 4: REUSE-AS-IS for gate 6.
- **The count check (gate 5):** no analog found (searched `docs/graph/`
  and the gates of items 3 and 4); a scratch script, as gate 4 of item 4
  was.
