# zk-isabelle: plan

*Archived on 2026-11-20, when the first slice was done. The current plan is [../ROADMAP.md](../ROADMAP.md).*

*Last updated 2026-11-19. Carried over from the planning document for this project.*

We check an Isabelle proof inside a zkVM, translate only the theorem statement to Lean, and use it in Lean as an axiom backed by the zero-knowledge receipt, so the Lean proof never has to be regenerated. The smallest end-to-end slice is one lemma in a session whose parent is Pure, which fits a few-hour agent build if the exporter and the checker behave.

## How it fits together

1. **Record:** Isabelle2025 builds a tiny session with `record_proofs=2`, so the kernel keeps full proof terms.
2. **Export:** `isabelle_dedukti` writes Pure and the session out as Dedukti (`.dk`) files. Parent sessions, Pure included, are exported first.
3. **Check in the zkVM:** a guest program (RISC Zero or SP1) runs the Kontroli library over all the `.dk` files and commits a public output.
4. **Prove:** the host produces the receipt.
5. **Translate the statement:** the theorem's Dedukti type becomes a Lean proposition.
6. **Use in Lean:** the statement enters as an `axiom`, a build step verifies the receipt and checks that it matches the axiom, and `#print axioms` shows the axiom as the external dependency.

## What the receipt commits to

The receipt says "these files type-check", so its public output has to pin down which files and which theorem.

- **Inputs:** a hash of every `.dk` file checked, including the Pure prelude that encodes Isabelle's logic.
- **Target:** the name of the theorem's constant and its type, printed canonically.
- **Axioms:** the list of constants declared without a body, or a check inside the guest that this list equals a fixed allow-list. Dedukti accepts any declared symbol of type `prf P` with no body, so without this check a file could simply declare the theorem.

How the exporter represents a proved theorem (a definition with its proof as body, or something else) is not yet confirmed, and it decides how the axiom check is written.
*Found (2026-11-19):* a proved theorem arrives as `thm name : statement := proof.`, and an axiom as a declaration without a body. The guest commits every declaration without a body and every rewrite rule; the verifier checks both lists against a reviewed policy (`zk/policy/pure.json`).

## Binding the Lean statement to the receipt

There are two ways to make sure the Lean axiom is the statement the receipt vouches for:

1. **Compare outside the guest (first version).** A script or Lake step verifies the receipt, reads the statement it commits to, and compares it with the Dedukti statement the Lean axiom was generated from. The Dedukti to Lean translation then runs outside the zkVM and is trusted separately.
2. **Translate inside the guest (later).** The Dedukti to Lean statement translator runs inside the guest, so the receipt itself attests "this Lean statement is the translation of a theorem whose proof checked". The build step then compares the Lean text directly.

## Steps

| # | Step | Needs | Done when |
| --- | --- | --- | --- |
| 1 | Export Pure | Isabelle2025, the `isabelle_dedukti` component, `kocheck` | Pure's `.dk` (about 60K) checks with `kocheck` natively |
| 2 | Tiny session | A session `ZK_Demo = Pure` with `options [export_theory,export_proofs,record_proofs=2]` and one lemma, `(A ⟹ B ⟹ C) ⟹ (A ⟹ B) ⟹ A ⟹ C` | Its `.dk` checks natively and the lemma's constant is found in the output |
| 3 | Kontroli as guest | A RISC Zero or SP1 guest that reads the `.dk` text as input, checks sequentially, and commits the output above | The guest runs in execute mode on Pure plus the demo, with its cycle count recorded |
| 4 | Real receipt | A prover on a machine with enough memory | A receipt verifies locally; proving time and receipt size are recorded |
| 5 | Lean statement | For Pure: `prop` to `Prop`, ⟹ to →, ⋀ to ∀, by hand or with a short script | The Lean file with the axiom compiles |
| 6 | Binding | A script or Lake step that verifies the receipt and compares its statement with the one the axiom was generated from | Changing one character of the axiom makes the build fail |
| 7 | Demo | A small Lean corollary that uses the axiom | `#print axioms` lists only the Isabelle axiom and Lean's standard ones |

The Lean end of the Pure demo looks like this:

```lean
-- Backed by receipt <hash>; checked by the Lake step, not by Lean.
axiom isa_ZK_Demo_lemma : ∀ A B C : Prop, (A → B → C) → (A → B) → A → C
```

## First slice versus next stage

**First slice (a few hours):** steps 1 to 5 on the Pure lemma, with step 6 done as a plain script outside Lean that compares the receipt's statement text with the expected Dedukti text. If real proving is too slow, show the execute-mode cycle count next to the native check and say so. To de-risk the zkVM part in parallel, the kontroli-rs repository ships an Isabelle/Pure example file (`examples/pure.dk`) that can be the first guest input before our own export works.

**Next stage:**

- A HOL Groups lemma, such as commutativity of addition in a commutative monoid. The Groups export is about 12M of `.dk`, so the cycle cost becomes the real question.
- An automatic Dedukti to Lean statement translator, then that translator running inside the guest (the second binding above).
- A Lake step that verifies the receipt during the build, and a comparison of RISC Zero and SP1 on the same input.

## Unknowns to test first

1. **Exporter on our setup:** the `isabelle_dedukti` README says it targets Isabelle2025, but nobody here has run it yet. This is the first thing to try.
   *Found (2026-11-19):* it works on Isabelle2025 at commit `925d138`. Its output is written for `dkcheck`; `kocheck` needs two textual changes first (drop `#REQUIRE` lines and each module's own name prefix), done by `examples/normalise.sh`. The `kocheck` route is no longer exercised in the exporter's own CI.
2. **Kontroli in a zkVM guest:** the `kontroli` library is `#![no_std]`, which is promising. Its dependencies and the parallel features of `kocheck` (`-j`, `-c`) are untested for a guest target; the guest should check sequentially.
   *Found (2026-11-19):* `kontroli` 0.4.0 builds unchanged for RISC Zero 3.1.0 and checks sequentially in the guest (`zk/`). One thing to carry over from `kocheck`: a rewrite rule is type-checked only if its pattern variables are annotated, and is added either way, so the journal also lists every rewrite rule.
3. **Proof cost:** Pure at about 60K should be cheap. Groups at about 12M is unmeasured and may need continuations or recursion to stay practical.
   *Found (2026-11-19):* Pure (48K after normalisation) costs 27.2 million guest cycles, about 570 cycles per byte; the demo lemma adds about one million. A linear guess for Groups is several billion cycles. Real proving of the demo (succinct receipt, CPU only, 24 cores) took 34.5 minutes and gave a 232 KB receipt.
4. **Theorem shape in the export:** whether theorems arrive as definitions with proof bodies (see the axiom check above), and whether the exporter rejects oracles such as `sorry` and `skip_proofs`.
   *Found (2026-11-19):* every theorem arrives as `thm name : statement := proof.`, so the checker type-checks its body; axioms arrive as declarations without a body (eight in Pure). On a proof that uses `sorry`, the exporter crashes while decoding the proof, prints a stack trace, still exits with status 0, and leaves the theorem out of the `.dk` file. So the export scripts check that the target theorem is present, and the guest requires it.
5. **HOL statements in Lean:** HOL's `bool` versus Lean's `Prop`, and Isabelle type classes such as `comm_monoid_add`, make the translator the hardest part of the next stage. For the Pure lemma the mapping is direct.

## Trust base

Kontroli rechecks every proof from the exported terms, so the Isabelle kernel and the exporter's translation of proofs drop out of what must be trusted: a wrong proof term fails to type-check. What does not drop out is everything that fixes what the checked statement means. That remains trusted:

| # | Trusted | Why it matters | Mitigation |
| --- | --- | --- | --- |
| 1 | The Dedukti encoding of Pure: the prelude and theory signature the exporter emits | It fixes what the constants and axioms mean. An extra or wrong axiom there would make false statements check. | The receipt commits to a hash of every checked file, so the verifier pins the prelude to one reviewed version. The guest also checks that the constants declared without a body equal a fixed allow-list. |
| 2 | How the exporter states the theorem | Proofs are rechecked, statements are not: the exported Dedukti type must mean the original Isabelle statement. | Review the exported statement of each target theorem by hand. The receipt commits to its canonical form, so the reviewed text is the one that was checked. |
| 3 | Kontroli, including its parser | A checker or parser bug could accept an ill-typed file. | Run the same code natively with `kocheck` first, and keep a deliberately broken fixture that must be rejected. |
| 4 | The zkVM and its verifier | An unsound proof system or verifier could produce or accept a false receipt. | Pin the guest image ID and verify against it; build the guest reproducibly. |
| 5 | The Lean statement translation and its binding to the receipt | The Lean axiom must mean the Dedukti statement, and it must be checked against this receipt and no other. | The binding step fails the build if the axiom or the receipt changes. Later, running the translator inside the guest moves the translation under the receipt. |

Lean's own kernel is trusted as usual, and the axiom is taken on trust as the price of skipping the Lean proof. This analysis is a reading of the design, not something tested yet.

## Sources

- [isabelle_dedukti](https://github.com/Deducteam/isabelle_dedukti): Isabelle2025 target, ROOT options, export commands, performance table.
- [kontroli-rs](https://github.com/01mf02/kontroli-rs): library and `kocheck` binary, `no_std` library, `examples/pure.dk`.
- [kocheck README on docs.rs](https://docs.rs/crate/kocheck/0.4.2/source/README.md): usage and concurrency flags.
