# zkVM: Kontroli inside RISC Zero

A RISC Zero guest that type-checks Dedukti files with the `kontroli`
library and commits what it checked to the journal (public output).

| Crate | Role |
| --- | --- |
| `core` | Types shared by everything: `GuestInput` (private input) and `Journal` (public output) |
| `checker` | The checking loop and the canonical printer, used natively and in the guest |
| `methods`, `methods/guest` | The guest program and the build that embeds its ELF and image ID |
| `host` | Feeds files to the guest: `native`, `execute`, `prove`, `image-id` |
| `verifier` | Accepts or rejects a receipt, translates its statement to Lean, and checks the Lean file bound to it |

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
declare the theorem. The verifier compares both lists with the policy in
`policy/pure.json` (see Verifier below).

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

## Real receipt (step 4)

```bash
./zk/prove.sh    # writes zk/receipts/ (about 35 minutes on the CPU)
./zk/verify.sh   # accepts the receipt and rejects four tampered variants
```

`zk/receipts/` holds the succinct receipt, its journal as JSON, the proving
statistics and the guest image ID. Measured on 2026-11-19 on a 24-core
x86-64 CPU with 125 GB of memory, without a GPU:

| Measure | Value |
| --- | --- |
| Proving time (succinct receipt) | 2,072 s (34.5 minutes), 739 CPU-minutes |
| Cycles | 28,210,180 user, 33,816,576 total (33 segments) |
| Receipt size | 232,034 bytes (bincode) |
| Journal size | 4,404 bytes |
| Receipt SHA-256 | `0545accc85376da5064c85a93ac90aacd16d6ceeecb888b948628ab150a2a2c9` |
| Verification time | well under a second |

## Verifier

`verifier` takes the receipt, a file with the expected image ID, a policy
and the expected theorem name. It accepts only if all of these hold:

1. The receipt verifies against the image ID. Dev-mode (fake) receipts are
   rejected whatever `RISC0_DEV_MODE` says.
2. The journal satisfies the policy `policy/pure.json`: the first files are
   `STTfa.dk` and `Pure.dk` with the pinned hashes, `eta` is off, and the
   declarations without a body and the rewrite rules are exactly those of
   STTfa and Pure. So the private demo file adds no axiom and no rule.
3. The journal names the expected theorem.
4. The statement translates into Lean (see `../lean/README.md`).

The policy was generated from a native check of `STTfa.dk` and `Pure.dk`
alone (not from the demo) and reviewed: 30 declarations (7 of STTfa, 15
constants and 8 axioms of Pure) and the 3 rules of STTfa.

`verify.sh` confirms that the verifier rejects the receipt with a wrong
image ID, a corrupted seal, a wrong theorem name, and a policy that leaves
out the axiom `Pure.equal_elim`.

## A second receipt, for the binding test

`receipts/other/` holds a second real receipt from the same guest and the
same three files, for another theorem of the demo file,
`ZK_Demo_Demo.proof_208` (2,100 s of proving, 232,090 bytes).
`lean/check-binding.sh` puts it in place of the committed receipt and
confirms that `lake build` fails: the receipt is valid, but it is about
the wrong theorem.

Verified on its own (`--theorem ZK_Demo_Demo.proof_208`), it passes the
receipt check, the policy and the theorem check, and is then rejected at
the Lean translation: its statement contains `Pure.prop_const`, Isabelle's
`PROP` marker for protected goals, which is outside the fragment the
translator maps.
