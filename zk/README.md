# zkVM: Kontroli inside RISC Zero

A RISC Zero guest that type-checks Dedukti files with the `kontroli`
library and commits what it checked to the journal (public output).

| Crate | Role |
| --- | --- |
| `core` | Types shared by everything: `GuestInput` (private input) and `Journal` (public output) |
| `checker` | The checking loop and the canonical printer, used natively and in the guest |
| `methods`, `methods/guest` | The guest program and the build that embeds its ELF and image ID |
| `host` | Feeds files to the guest: `native`, `execute`, `prove`, `image-id` |

Versions: `risc0-zkvm` 3.1.0 (toolchain installed with `rzup install`),
`kontroli` 0.4.0, the library behind `kocheck` 0.4.2.

## What the guest does

The guest reads the files (in dependency order) and the name of the target
theorem. For each file it computes the SHA-256 hash, wraps the file in a
module named after it, and parses and checks every command in order,
exactly as `kocheck` does without `-j` and `-c`: the type of every new
constant is checked, the body of every definition and theorem is checked
against its type, and every rewrite rule is added. If anything fails to
parse or check, or the target theorem is not introduced as a `thm`, the
guest panics and no receipt can exist.

The journal holds:

- `files`: the name and SHA-256 hash of every checked file, in order;
- `eta`: whether conversion was checked modulo eta (it is not, for Pure);
- `theorem` and `statement`: the target theorem and its type, printed
  canonically (every application and binder in parentheses, constants
  fully qualified, bound variables by name);
- `declarations`: every constant introduced without a body, with its type.
  Those whose type is a proof (`STTfa.Prf ...`) act as axioms;
- `rules`: every rewrite rule, with the module that adds it and whether
  Kontroli type-checked it. Kontroli type-checks a rule only if all its
  pattern variables are annotated, and adds it either way, so a rule in a
  private file could otherwise change the logic unseen.

Why the declarations and rules are public: Dedukti accepts any declared
constant of type `Prf P` without a proof, so a private file could simply
declare the theorem. The verifier compares both lists with an allow-list.

For the demo, the journal lists 30 declarations (7 from `STTfa.dk`, among
them the definitions `El` and `Prf` that have no body; 23 from `Pure.dk`,
among them the 8 Pure axioms), 3 rules (all in `STTfa.dk`, none
type-checked), and nothing from the demo file.

## Execute mode (step 3)

```bash
./zk/execute.sh
```

The script runs the checker tests natively, runs the guest in the executor
on `STTfa.dk`, `Pure.dk` and `ZK_Demo_Demo.dk`, compares the journal with
the native one, and confirms that the guest panics on the broken fixture.

Measured on 2026-11-19 (24-core x86-64, image ID
`1e2afb67ec72e908ef5d44d1554583d90e9f3446c0aeb0d55c9f82ba766d2eec`):

| Input | User cycles | Segments (2^20 cycles) | Execute time |
| --- | --- | --- | --- |
| `STTfa.dk` + `Pure.dk` + `ZK_Demo_Demo.dk` | 28,210,180 | 33 | 0.35 s |
| `STTfa.dk` + `Pure.dk` alone (target `Pure.protectD`) | 27,236,641 | 32 | |
| Broken fixture | guest panics: `Typing(Unconvertible)` | | |

Almost all the cost is rechecking Pure (about 570 cycles per byte of
`.dk`); the demo adds about one million cycles.

The image ID depends on the exact guest build. It is reproducible only
with RISC Zero's Docker build, which this prototype does not use yet.
