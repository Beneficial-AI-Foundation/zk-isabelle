# Item 3: theory dependency graph

Source: [docs/ROADMAP.md](../ROADMAP.md), item 3:

- A generator reads the ROOT files of Isabelle and of l4v at its pinned
  commit with `L4V_ARCH=RISCV64`, resolves every import (failing on any it
  cannot resolve), and writes a JSON graph and an interactive page.
- A theory is essential when it is in the import closure of the seL4
  sessions chosen for S6.
- The README gets the theory counts of every stage and a Mermaid diagram
  of the needed sessions, coloured by stage.

Repo: `Beneficial-AI-Foundation/zk-isabelle` (private), branch
`item-03-theory-graph` off `main` at fb75ca7. The changes stay uncommitted
until they are approved. Then one commit is made, the branch is
fast-forwarded into `main`, and `main` is pushed.

## Decisions (confirmed 2026-11-24)

1. **The S6 sessions.** Recommended: functional correctness and security,
   that is `AInvs`, `Refine`, `CRefine`, `Access`, `InfoFlow` and
   `InfoFlowC`. Sizes at the pin below (as the final generator measures
   them), beyond the 425 theories of S1 to S5:

   | Choice | S6 sessions | S6 theories | S6 lines | S1 to S6 |
   | --- | --- | --- | --- | --- |
   | Functional correctness | `AInvs`, `Refine`, `CRefine` | 298 | 280,108 | 723 theories, 473,526 lines |
   | Plus security (recommended) | also `Access`, `InfoFlow`, `InfoFlowC` | 377 | 343,501 | 802 theories, 536,919 lines |
   | Plus the binary-verification export | also `SimplExport`, `SimplExportAndRefine` | 391 | 350,085 | 816 theories, 543,503 lines |

   - The Secure Stack's claim is isolation as a theorem. For seL4 that is
     integrity (`Access`) and confidentiality (`InfoFlow`, `InfoFlowC`),
     which rest on functional correctness. Together they add 79 theories,
     about 10% of the total.
   - The binary-verification sessions prove that the exported
     graph-language program refines the C semantics. The other half of
     binary verification, comparing that program with the binary, runs in
     HOL4 and SMT solvers (graph-refine), outside this pipeline. So these
     sessions alone give no theorem about the binary.
   - The capDL sessions (`DSpec`, `DBaseRefine`, `DRefine`, `DPolicy`,
     `SepDSpec`, `DSpecProofs`) have no RISCV64 version.
   - `CRefine` brings in the C parser, AutoCorres and `CSpec`.

   The choice is recorded in `docs/graph/config.json`, the S6 row of the
   roadmap and the README. The page shows what every other candidate
   would add, so a later stage review can widen it.
2. **The l4v pin.** l4v at 18e1416c52d92b861674c096f8b4a5a183c7c63f, the
   commit seL4's verification manifest pins at manifest commit
   05d4186be77365d4f95f8ff845d23591874eb411 (2026-11-24). The manifest is
   updated by seL4's CI several times a week, so the pin moves only by a
   commit that regenerates the graph. The pin lives in
   `docs/graph/config.json`, and the generator fails if the l4v checkout it
   is given is not at that commit.
3. **The real design spec, not its skeletons.** The executable
   specification (`ExecSpec`, the `*_H` theories and `MachineTypes`) is
   generated from seL4's Haskell model. The build script runs l4v's own
   translator (`make design` in `spec/design`, 18 seconds, Python 3,
   `cpp` and `rsync`) in a scratch worktree of l4v at the pin. The skeletons carry
   the same theory headers, but only about half the lines, so line counts
   on the skeletons would be wrong.
4. **Isabelle2025 until item 5.** The graph is generated against the
   installed Isabelle2025, because gate 3 runs `isabelle build`, which
   needs an installed Isabelle. Every import of l4v at the pin resolves
   against Isabelle2025's theories. Item 5 regenerates the graph on
   Isabelle2025-2; its done-when gains that step.
5. **Python 3, standard library only, for the generator.** The graph is
   a documentation tool, not part of the pipeline, so it stays out of the
   Rust workspace. `graph.json` (about 240 KB) is committed so that item 9
   and reviews can read it; the page is built into `docs/graph/out/`,
   which is not committed, and published as the org-shared claude.ai page
   of decision D5. Publishing updates the existing page
   (https://claude.ai/artifact/1ibvN77antNXQvJh6q5x2r), so its link stays.

All five were confirmed on 2026-11-24, with the recommended S6 choice.

## Facts checked (`main` at fb75ca7, l4v at the pin, Isabelle2025, 2026-11-24)

- A prototype of the generator and the page was written on 2026-11-20
  outside the repository. At the pin it parses 187 sessions and finds 912
  theories for S1 to S5 plus every S6 candidate, in 4 seconds.
- Counts per stage at the pin (first stage whose closure holds the
  theory), with the generated design spec:

  | Stage | Theories | Lines |
  | --- | --- | --- |
  | S1 | 14 | 17,698 |
  | S2 | 82 | 74,000 |
  | S3 | 67 | 26,713 |
  | S4 | 145 | 49,158 |
  | S5 | 117 | 25,849 |

  S1 and S2 match the roadmap. S3 is `Word_Lib` (57), the 8 HOL-Library
  theories and 2 of HOL-Eisbach. With the recommended S6 choice, 48 of
  the 425 theories of S1 to S5 are not essential.
- The local l4v checkout is at 771ae43c1 (2026-11-09), 9 commits behind
  the pin. The prototype gives the same 912 theories at both commits.
- Running the prototype on the skeletons and on the generated design spec
  gives the same theories and the same imports. Only the line counts
  differ: S5 has 12,557 lines on the skeletons and 25,849 on the generated
  files (70 theories are generated, `MachineTypes` among them).
- Five theories come from the seL4 C build, not from l4v's sources:
  `Kernel_Config` (`spec/machine/RISCV64/`) and the bitfield theories
  `structures_defs`, `structures_proofs`, `shared_types_defs` and
  `shared_types_proofs` (`spec/cspec/c/build/RISCV64/generated/arch/object/`).
  Building them needs seL4's CMake build and a cross compiler.
- `isabelle build -n -l` lists, for each session to build, the theory
  files it loads, in 4 seconds and without building. l4v's own
  `misc/scripts/thydeps` is a thin wrapper around it. Things to know:
  - It exits 1 when the sessions are not built, even with no error.
  - A session also loads the theories of every session it names under
    `sessions` that is not an ancestor. So a theory file is listed under
    each session that loads it, and a theory in `ExecSpec`'s directories
    that `ExecSpec` itself does not import (`Kernel_Config_Lemmas`) is
    listed only under the sessions that load it.
  - It stops at missing files. With the generated design spec and stubs
    for the five C-build theories, `kernel_all.c_pp`, the directory
    `generated/sel4`, the three generated ML files of the C parser
    (`StrictC.grm.sig`, `StrictC.grm.sml`, `StrictC.lex.sml`) and two
    document files of `ASpec` (`VERSION.tex`, `git-root.tex`), it lists
    46 sessions with no error.
- Comparing the prototype with that listing found three defects:
  - **A lookup Isabelle does not make.** `AutoCorresTest` (session
    `AutoCorresCRefine`) imports `Refine_C` without its session name. The
    prototype found it in the parent session `CRefine`; Isabelle looks for
    `proof/crefine/autocorres-test/Refine_C.thy` and fails, so
    `AutoCorresCRefine` does not load upstream at the pin.
  - **A skeleton used where the generated file exists.** The prototype
    resolves `ExecSpec.MachineTypes` to `spec/design/m-skel/RISCV64/`;
    Isabelle loads `spec/machine/RISCV64/MachineTypes.thy`.
  - **Unavailable sessions loaded.** The capDL sessions and the
    `Sep_Algebra` theories that only they use (81 theories in all) are in
    the prototype's graph, although they have no RISCV64 version.

  For every other theory, the prototype's session agrees with Isabelle's
  listing.
- Isabelle's HOL ROOT declares `Main` and `Complex_Main` as `(global)`
  theories; that is why l4v can import `Main` without a session name.

## Rules the generator follows

These are Isabelle's rules; gate 3 checks that the generator applies them
as Isabelle does.

- **Sessions.**
  - Read `ROOTS` and `ROOT` files recursively from `$ISABELLE_HOME` and
    from l4v.
  - Substitute `$L4V_ARCH` (RISCV64) and `$ISABELLE_HOME`.
  - A session's directories are its own directory and its
    `directories`.
  - Theories under a `[condition = ...]` option are skipped: in l4v they
    repeat an unconditional entry.
- **Unavailable and broken sessions.**
  - A session whose directory does not exist for RISCV64, or whose
    ancestor is unavailable, is listed as unavailable and not loaded.
  - A session that Isabelle itself cannot load at the pin is named in
    the config as broken upstream, with the reason, and not loaded:
    `AutoCorresCRefine`.
- **A theory's session** is the one whose directories hold its file. The
  generator fails if two sessions claim the same directory. The theory's
  name is Isabelle's long name, `Session.Theory`.
- **Imports, in Isabelle's order.** An import with a `/`, or starting
  with `~~/`, is a path: relative to the importing file, or to
  `$ISABELLE_HOME`. A plain name is tried in this order:
  1. a qualified name `Session.Theory`;
  2. a global theory (`Main`, `Complex_Main`);
  3. a theory of the importing session, found in its directories;
  4. otherwise a file relative to the importing file's directory.
- **Generated files.** The design spec is generated before the generator
  runs, so it is read like any other file. The five C-build theories are
  a closed list in the config, with the imports their generators write
  (l4v's `gen-config-thy.py` at the l4v pin: `Kernel_Config` imports
  `Word_Lib.WordSetup`; seL4's `bitfield_gen.py` at the manifest's seL4
  commit 78b0c34ef: `NAME_defs` imports `CSpec.KernelState_C` and
  `NAME_proofs` imports `NAME_defs`). A missing one enters the graph with
  those imports and no lines, and the README says that line totals leave
  them out; a present one is read like any other file. Both are marked
  `generated: "C build"`. Any other missing file fails the generator.
- **Theory headers** are read with one lexer, as Isabelle reads them:
  comments nest and hide everything inside them, cartouches (in either
  encoding) nest and hide comment markers, and quoted strings are kept
  whole. The header must name the theory of its file; a header that cannot
  be read fails the generator.
- **Stages.** The roots of the stages are:
  - S1: `HOL.Nat`;
  - S2: `HOL.Main`;
  - S3: the root theories of `Word_Lib`;
  - S4: those of `Basics`, `Eisbach_Tools`, `ML_Utils`, `Monads` and
    `Lib`;
  - S5: those of `ExecSpec` and `ASpec`;
  - S6: those of the chosen sessions.

  A theory's stage is the first stage whose import closure holds it;
  theories that only other S6 candidates need have no stage. A theory is
  essential when it is in the closure of the chosen S6 sessions.
- **Candidates for S6.**
  - Every session defined in l4v's `proof/ROOT`, plus `DSpec`,
    `TakeGrant`, `ASepSpec` and `CSpec`.
  - Each is grouped as functional correctness, security, capDL, binary
    verification or other, and marked available, unavailable or broken
    upstream.
  - The page shows what each would add beyond S1 to S5 and beyond the
    chosen sessions.

## Scope

1. `docs/graph/build.sh L4V_CHECKOUT [--check-isabelle]`:
   - checks that the tools it needs are on the `PATH`, and runs the
     parsers' regression cases;
   - creates a scratch worktree of the given l4v checkout at the pin, and
     runs `make design` in its `spec/design` with `L4CAP` set to the
     worktree's Haskell model (the translator reads the model from an
     inherited `L4CAP` otherwise); it checks that a theory was written for
     every skeleton of the architecture, and prints the worktree's commit;
   - runs the generator;
   - with `--check-isabelle`, also runs the cross-check;
   - removes the worktree on exit.

   It reads `ISABELLE_HOME` from `isabelle getenv`.
2. `docs/graph/theory_graph.py`, the generator, following the rules
   above. It writes:
   - `docs/graph/graph.json`;
   - the page `docs/graph/out/theory-graph.html`;
   - the generated part of the README, between the markers
     `<!-- theory-graph:begin -->` and `<!-- theory-graph:end -->`: the
     Mermaid diagram and a table of theories and lines per stage.

   It prints the counts, the C-build placeholders, and the unavailable and
   broken sessions.
3. `docs/graph/check_isabelle.py`, the cross-check (gate 3). It writes
   the closed list of stubs into the worktree, then, over every stage
   session and every available candidate, runs `isabelle build -n -l`
   and `docs/graph/isabelle_imports.scala` (through `isabelle scala`;
   it prints Isabelle's name, file and direct imports of every theory
   that `Sessions.deps` loads), and compares both with `graph.json`.
   `docs/graph/test_theory_graph.py` holds the parsers' regression cases,
   including headers with comments, cartouches and decoy headers.
4. `docs/graph/config.json`: the pins (manifest, l4v, Isabelle, arch);
   the stage roots; the candidates with their groups; the chosen S6
   sessions; the C-build placeholders; the stubs of the cross-check; the
   sessions broken upstream, with their reasons.
5. `docs/graph/template.html`, the page:
   - the S6 choice, with what each candidate adds;
   - theories and lines per stage;
   - the sessions, filtered by stage, each opening onto its theories;
   - a search for any theory, showing its imports, the theories that
     import it, and its closure;
   - how the graph was made, with the pins.

   It is a single HTML file with the data inlined, readable in light and
   dark mode and at phone width. It loads its fonts from Google Fonts,
   with system fallbacks, and has no `<!doctype>` or `<html>` wrapper,
   because claude.ai adds them when it publishes the page.
6. `docs/graph/README.md`: what the graph is, how to run `build.sh`, the
   rules above, the outputs, and how to move the pin.
7. `docs/graph/.gitignore`: `out/`.
8. **`README.md`:**
   - the status table gets the theory counts for S3 to S6 (67, 145, 117
     and the S6 count of the chosen sessions), and S0 is at 3 of 6;
   - the "Now" line names item 4, then items 5 and 6;
   - a section "Theory graph" holds the generated part and links the page
     and `docs/graph/`;
   - the Documents table gains a row for `docs/graph/`.
9. **`docs/ROADMAP.md`:**
   - item 3 is ticked, with a link to this plan;
   - the S3 to S6 rows of the Stages table get their counts, and the S6
     row names the chosen sessions; its note on the C parser says what
     the graph shows (`Main`, `Word_Lib` and one theory each of `Basics`
     and `ML_Utils`), and a sentence after the table says how many S1 to
     S5 theories the chosen sessions need (377 of 425);
   - the Size risk uses the measured lines of S1 to S6 instead of "about
     550,000";
   - item 5's done-when adds "the theory graph regenerated on
     Isabelle2025-2";
   - item 25's "Pin l4v to the manifest's commit" becomes "Use the l4v
     pin of `docs/graph/config.json` (item 3)".
10. **`CLAUDE.md`:**
    - the prerequisites gain Python 3, `cpp` and `rsync`, and a clone of
      l4v, used by `docs/graph/`;
    - the versions line gains the l4v pin;
    - the layout line lists `docs/graph/`;
    - the check scripts gain `docs/graph/build.sh`.
11. This plan is updated in place with any refinement.

Out of scope:
- the manifest and theory interfaces (item 9), which read the parents
  from `graph.json`;
- running the seL4 C build to get the five C-build theories;
- moving the pin after this item;
- CI (item 6): the generator needs Isabelle and l4v, which CI does not
  have.

No change to `zk/`, `lean/`, `dedukti/` or `isabelle/`.

## Commits

1. **Add the theory dependency graph and choose the S6 sessions.**
   Changes 1 to 11.

## Interface

- **Frozen:** everything outside `docs/`, `README.md` and `CLAUDE.md`.
- **Fixed by this item for item 9:**
  - `graph.json` has keys `source`, `stages`, `s6`, `sessions` and
    `theories`.
  - Each theory has `name` (`Session.Theory`), `session`, `stage` (`S1`
    to `S6`, or null for a theory that only other S6 candidates need),
    `essential`, `file` (relative to the Isabelle or l4v root, prefixed
    `isabelle/` or `l4v/`), `lines`, `generated` and `imports` (names).
  - Output is sorted, with no timestamps, so equal inputs give equal
    bytes.
- **Free:** the page's layout, and the README section's wording outside
  the markers.

## Stop conditions

Done when:

- `build.sh` exits 0 at the pin with no unresolved import, apart from the
  five C-build placeholders;
- the S6 sessions are chosen and recorded in `config.json`, the roadmap
  and the README;
- the counts and the diagram are in the README;
- the page is published, and you have shared it with the org ([you]).

## Gates

1. **Build.** `docs/graph/build.sh <l4v checkout>` exits 0 and prints:
   - S1 14, S2 82, S3 67, S4 145, S5 117, and the S6 count of the chosen
     sessions (377 for the recommended choice);
   - 0 unresolved imports, and the 5 C-build placeholders;
   - the 6 capDL sessions as unavailable, and `AutoCorresCRefine` as
     broken upstream.
2. **Deterministic and current.** A second run leaves `git status`
   unchanged: `graph.json` and the README section are byte-identical.
3. **Isabelle agrees.** `build.sh --check-isabelle` passes:
   - `isabelle build -n -l` reports no error (exit 0 or 1);
   - every theory of the graph is listed by Isabelle, under its session
     or under a session that loads it through `sessions`;
   - every l4v theory Isabelle lists is in the graph, apart from theories
     of sessions that the graph reaches only through imports (neither a
     stage session nor a read S6 candidate), which the check prints with
     their count;
   - for the Isabelle distribution's sessions, the graph's theories are a
     subset of Isabelle's listing;
   - every theory of the graph has the name and exactly the direct imports
     that Isabelle's `Sessions.deps` gives it (compared by file, Pure left
     out), so the check covers the import edges item 9 reads, not only
     which files exist.
4. **Graph invariants,** checked by the generator:
   - the import graph is acyclic;
   - no theory imports a theory of a later stage;
   - each theory file lies in exactly one session's directories;
   - every stage from S2 on imports some theory of the stage before.

   The closures of the stages are not nested, as first planned: S3 holds
   all of `Word_Lib`, including theories such as `Word_Lib.Examples` that
   no later stage imports.
5. **Page.**
   - The built page is under 16 MB.
   - Its script parses (`node --check` on the extracted script).
   - Publishing it to the existing link succeeds.
6. **Docs.**
   - The link and path check of item 2 passes on the changed Markdown.
   - After the push, the Mermaid diagram renders on GitHub.
7. **Prose and standalone.** New prose has no contractions and no
   em-dashes. A scan of the changed files for absolute paths under the
   home, mount and temporary directories of the build machine finds
   nothing; `graph.json` uses only paths relative to the Isabelle and l4v
   roots.
8. **Scope.** `git diff --stat main` touches only `docs/`, `README.md` and
   `CLAUDE.md`.

## Reuse audit

- **The 2026-11-20 prototype** (generator, page builder and page
  template): EXTEND. The changes are:
  - the real design spec, so the skeleton lookups go;
  - Isabelle's import order, so the lookup in parent sessions goes;
  - unavailable and broken-upstream sessions;
  - the config file;
  - theory names instead of numeric ids in `imports`;
  - the `essential` flag and deterministic output;
  - the README section writer;
  - the page builder merged into the generator.
- **The prototype's HOL closure counter:** subsumed by the generator, not
  brought in.
- **l4v's `misc/scripts/thydeps`:** it wraps `isabelle build -l` and gives
  files per session, but no import edges, so it cannot be the generator.
  `check_isabelle.py` reuses its approach, including the exit code 1 for
  sessions that are not built. It is not vendored.
- **`isabelle build -n -l`:** REUSE-AS-IS, as the independent check of
  gate 3.
- **Isabelle's own theory graph:**
  - `isabelle build -o browser_info` needs full builds of every session.
  - An Isabelle/Scala program against `Sessions.deps` gives Isabelle's
    exact import graph without building, but depends on an internal API
    that changes between releases.

  The first is not used. The second is REUSE-AS-IS as the edge check of
  gate 3 (`isabelle_imports.scala`, about 40 lines), not as the generator:
  the generator must also run where Isabelle's internals have moved, and
  two implementations that agree are the point of the gate. Item 5 reruns
  the check on Isabelle2025-2.
- **l4v's design-spec translator** (`make design`, which runs
  `tools/haskell-translator/make_spec.sh`): REUSE-AS-IS.
- **Item 2's link and path check:** reused for gate 6.
