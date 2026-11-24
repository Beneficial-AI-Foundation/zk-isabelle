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

For Pure, the journal lists 30 declarations (7 from `STTfa.dk`, among them
the definitions `El` and `Prf` that have no body; 23 from `Pure.dk`, among
them the 8 Pure axioms) and 3 rules (all in `STTfa.dk`, none
type-checked).

## Execute mode

```bash
./zk/execute.sh
```

The script runs the checker tests natively, runs the guest in the executor
on `STTfa.dk` and `Pure.dk` with the target `Pure.protectD`, compares the
journal with the native one, and confirms that the guest panics on the
broken copy `pure/broken/Pure.dk` (see `../dedukti/README.md`).

Measured on 2026-11-24 (24-thread x86-64, image ID
`42ce92e3bae3f88e70ad16c401404aecc51658930cb3cd5c9d91d3fb01513957`):

| Input | User cycles | Segments (2^20 cycles) | Execute time |
| --- | --- | --- | --- |
| `STTfa.dk` + `Pure.dk` (target `Pure.protectD`) | 27,236,641 | 32 | 0.34 s |
| `STTfa.dk` + `broken/Pure.dk` | guest panics: `check failed: Pure.dk: command 34: Typing(Unconvertible)` | | |

The cost is about 560 cycles per byte of `.dk`.

The image ID, and slightly the cycle count, depend on the exact guest
build, down to the doc comments of the crates the guest uses and the path
of the checkout. On 2026-11-24, changing the example in one doc comment of
`core` changed the image ID from `1e2afb67…` to `42ce92e3…` (reverting the
comment restored it), and building the same source in a second checkout
gave `09623db8…` and 27,319,335 cycles. The numbers above are those of the
main checkout. Builds are reproducible across machines only with RISC
Zero's Docker build, which this prototype does not use yet (roadmap item
16).

## Proving

`main` holds no receipt until roadmap item 18 proves Pure again in the
per-theory format. The `prove` command of the host makes one:

```bash
cd zk && cargo run --release -p host -- prove --theorem Pure.protectD \
  --receipt protectD.receipt --journal protectD.journal.json \
  --stats protectD.stats.json ../dedukti/pure/STTfa.dk ../dedukti/pure/Pure.dk
```

The verifier would reject such a receipt, for two reasons: its policy
expects at least one theory file after the prelude (see Verifier below),
and it always translates the statement to Lean, which fails on
`Pure.prop_const` until item 11. Item 18 redesigns the policy for
per-theory receipts.

The first slice's receipt (Pure plus one lemma, 28.2 million cycles) took
34.5 minutes on a 24-core CPU without a GPU and is 232 KB. Its
measurements are in `docs/archive/first-slice.md`; the receipt and the
scripts that made and checked it are on the branch `demo`.

## Verifier

`verifier` takes the receipt, a file with the expected image ID, a policy
and the expected theorem name. It accepts only if all of these hold:

1. The receipt verifies against the image ID. Dev-mode (fake) receipts are
   rejected whatever `RISC0_DEV_MODE` says.
2. The journal satisfies the policy `policy/pure.json`: the first files are
   `STTfa.dk` and `Pure.dk` with the pinned hashes, followed by at least
   one more file; `eta` is off; and the declarations without a body and
   the rewrite rules are exactly those of STTfa and Pure. So a private
   theory file adds no axiom and no rule.
3. The journal names the expected theorem.
4. The statement translates into Lean (`verifier/src/lean.rs`, with the
   rules recorded in
   [docs/EMBEDDING_DECISIONS.md](../docs/EMBEDDING_DECISIONS.md)), and,
   if a Lean file is given, the file is exactly the text the verifier
   generates.

The policy was generated from a native check of `STTfa.dk` and `Pure.dk`
alone and reviewed: 30 declarations (7 of STTfa, 15 constants and 8 axioms
of Pure) and the 3 rules of STTfa.

The unit tests in `verifier/src/main.rs` check the policy step without a
receipt: it rejects a declaration or a rewrite rule the policy does not
list (for example when the policy leaves out the axiom `Pure.equal_elim`),
a changed prelude hash, eta, and a journal with no file after the prelude.

On the branch `demo`, the script `verify.sh` also confirmed on a real
receipt that the verifier rejects a wrong image ID, a corrupted seal and a
wrong theorem name. Those checks need a receipt and return with item 18.
