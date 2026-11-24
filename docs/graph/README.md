# Theory graph

The dependency graph of every Isabelle theory on the path from HOL to the
seL4 proofs for RISCV64 (roadmap item 3). It gives each theory its session
and its stage, fixes which theories the chosen S6 sessions need, and gives
item 9 the parents of each theory.

| File | Content |
| --- | --- |
| `config.json` | The pins (Isabelle, l4v, seL4's verification manifest), the architecture, the roots of each stage, the chosen S6 sessions, the S6 candidates and their groups, the C-build placeholders, the sessions that do not load upstream, and the stubs of the Isabelle check |
| `build.sh` | Builds everything from an l4v checkout |
| `theory_graph.py` | The generator |
| `check_isabelle.py` | Compares the graph with Isabelle's own view of the same sessions |
| `isabelle_imports.scala` | Prints Isabelle's names and direct imports of every theory it loads, for `check_isabelle.py` |
| `test_theory_graph.py` | Regression cases for the header and ROOT parsers |
| `template.html` | The page, without its data |
| `graph.json` | The graph (generated, committed) |
| `out/theory-graph.html` | The page with its data (generated, not committed) |

The page is published as the
[theory graph page](https://claude.ai/artifact/1ibvN77antNXQvJh6q5x2r).

## Running it

```
docs/graph/build.sh /path/to/l4v --check-isabelle
```

`/path/to/l4v` is a git clone of [l4v](https://github.com/seL4/l4v) that
contains the pinned commit. The script:

1. checks that `git`, `make`, `python3`, `cpp`, `rsync` and `isabelle` are
   on the `PATH`, and runs the parsers' regression cases
   (`test_theory_graph.py`);
2. adds a scratch worktree of the clone at the pin;
3. generates the executable specification there with l4v's own translator
   (`make design` in `spec/design`, which needs Python 3, `cpp` and
   `rsync`), with `L4CAP` set to the worktree's Haskell model so that no
   other copy of the model is read, and checks that it wrote a theory for
   every skeleton of the architecture;
4. runs `theory_graph.py`, which writes `graph.json`, the page and the part
   of the top-level `README.md` between the markers
   `<!-- theory-graph:begin -->` and `<!-- theory-graph:end -->`;
5. with `--check-isabelle`, runs `check_isabelle.py`;
6. removes the worktree.

It takes about 40 seconds. Isabelle must be at the version the config
pins. The generator fails if the l4v worktree is not at the pin, if a
theory header cannot be read or names another theory, if an import does
not resolve, or if an invariant below does not hold. A second run on the
same inputs writes the same bytes.

## How the graph is made

These are Isabelle's rules; the Isabelle check confirms that the generator
applies them as Isabelle does.

- **Sessions.**
  - The ROOT files are read from `ROOTS` and `ROOT` files, recursively,
    from Isabelle and from l4v, with `$L4V_ARCH` set to RISCV64.
  - A session's directories are its own directory and its `directories`.
  - Theories listed only under a `[condition = ...]` option are left out;
    in l4v they repeat an unconditional entry.
- **A theory's session** is the one whose directories hold its file; the
  generator fails if two sessions claim a directory. A theory's name is
  Isabelle's long name, `Session.Theory`.
- **Imports, in Isabelle's order.** An import with a `/`, or starting with
  `~~/`, is a path: relative to the importing file, or to Isabelle's home.
  A plain name is tried in this order:
  1. a qualified name `Session.Theory`;
  2. a global theory (`Main`, `Complex_Main`);
  3. a theory of the importing session, found in its directories;
  4. a file next to the importing theory.
- **Generated files.**
  - The executable specification (`ExecSpec`'s `*_H` theories and
    `MachineTypes`) is generated before the generator runs, so it is read
    like any other file and marked `generated: "design spec"`.
  - The five theories that only the seL4 C build creates (`Kernel_Config`
    and the bitfield theories of `CSpec`) are a closed list in the config,
    with the imports their generators write: l4v's `gen-config-thy.py`
    and seL4's `bitfield_gen.py` at the commits the manifest pins. When
    such a file is missing, it enters the graph with those imports and no
    lines, since its size is known only after the C build. Line totals
    leave these out. Either way it is marked `generated: "C build"`.
  - Any other missing file fails the generator.
- **Theory headers** are read with one lexer, as Isabelle reads them:
  - comments nest and hide everything inside them;
  - cartouches, in either encoding, nest and hide comment markers;
  - quoted strings are kept whole.

  The header must name the theory of its file.
- **Stages.** The roots of the stages are:
  - S1: `HOL.Nat`;
  - S2: `HOL.Main`;
  - S3: the root theories of `Word_Lib`;
  - S4: those of `Basics`, `Eisbach_Tools`, `ML_Utils`, `Monads` and
    `Lib`;
  - S5: those of `ExecSpec` and `ASpec`;
  - S6: those of the chosen sessions.

  A theory's stage is the first stage whose import closure holds it.
  Theories that only other S6 candidates need have no stage. A stage is
  defined by its roots, not by sessions: S3, for example, also holds the
  HOL-Library and HOL-Eisbach theories that `Word_Lib` imports, and HOL's
  theories split between S1 and S2. A theory is
  **essential** when the chosen S6 sessions need it, that is, when it is in
  their closure.
- **S6 candidates.** Every session defined in l4v's `proof/ROOT`, plus
  `DSpec`, `TakeGrant`, `ASepSpec` and `CSpec`, each in a group of the
  config. The generator fails if a session of `proof/ROOT` is in no group.
  A candidate is:
  - **unavailable** when one of its directories, or one of a session it
    requires, has no RISCV64 version (the capDL sessions);
  - **broken** when Isabelle itself cannot load it at the pin
    (`AutoCorresCRefine`, whose test imports `Refine_C` without its
    session name);
  - **available** otherwise.

  Only available candidates are read.
- **Invariants,** checked by the generator:
  - the import graph has no cycle;
  - no theory imports a theory of a later stage;
  - every stage from S2 on imports some theory of the stage before.

  The closures of the stages are not nested: S3 holds all of `Word_Lib`,
  including theories such as `Word_Lib.Examples` that no later stage
  imports.
- **Line counts** include comments and blank lines.

## The Isabelle check

`check_isabelle.py` first writes the stubs of the config into the
worktree, so that Isabelle finds every file it expects:
- the C-build theories, with their imports from the config;
- `kernel_all.c_pp`;
- the generated ML files of the C parser;
- two document files of `ASpec`.

It then asks Isabelle about the stage sessions and every available S6
candidate, in two ways, without building anything:

- `isabelle build -n -l` lists, for each session, the theory files its
  build would load. l4v's `misc/scripts/thydeps` is a wrapper around it.
- `isabelle_imports.scala`, run with `isabelle scala`, calls
  `Sessions.deps`, the dependency computation that `isabelle build` starts
  with. It prints every theory Isabelle loads, with its file and its
  direct imports.

Then it checks three things:

1. **Every theory of the graph is listed by Isabelle,** under its own
   session or under a session that requires its session. A session also
   loads the theories of the sessions it names under `sessions`, so one
   file can be listed under several sessions.
2. **Every l4v theory Isabelle lists is in the graph,** unless its session
   is neither a stage session nor a read S6 candidate. The graph reaches
   such sessions only through imports, so their unimported theories are
   left out. The check prints them.
3. **Every theory of the graph has the name and the direct imports that
   Isabelle gives it.** Imports are compared by file, since Isabelle names
   a global theory such as `Main` without its session; Pure is left out of
   both sides.

## Moving the pins

seL4's verification manifest
([`default.xml`](https://github.com/seL4/verification-manifest/blob/master/default.xml))
names the l4v commit that seL4's CI last verified, and changes several
times a week. To move the l4v pin:

1. put the manifest commit, its date and its l4v commit in `config.json`;
2. fetch that l4v commit into the clone;
3. run `build.sh --check-isabelle`;
4. commit the config, `graph.json` and `README.md` together.

Moving to a new Isabelle version is the same, with `pins.isabelle` set to
its `ISABELLE_IDENTIFIER`.
