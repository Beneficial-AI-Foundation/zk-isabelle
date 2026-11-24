# Item 4: `docs/EMBEDDING_DECISIONS.md` skeleton, and non-empty type variables

Source: [docs/ROADMAP.md](../ROADMAP.md), item 4, and
[issue 6](https://github.com/Beneficial-AI-Foundation/zk-isabelle/issues/6):

- `docs/EMBEDDING_DECISIONS.md` records how an Isabelle statement becomes a
  Lean statement: the general rules G1 to G6, the soundness rule of
  decision D3, an interpretation table and per-theory notes. Its first
  entries are the rules `zk/verifier/src/lean.rs` applies today.
- Before those rules are recorded, the rule for type variables is fixed:
  a type binder becomes `∀ (x : Type) [Nonempty x]`, with a unit test.
- The two HOL rules of issue 6 (`HOL.type_class a` becomes `Nonempty a`;
  constants become `opaque`) are recorded; item 11 implements them.

Repo: `Beneficial-AI-Foundation/zk-isabelle` (private), branch
`item-04-embedding-decisions` off `main` at d56af1d. The changes stay
uncommitted until they are approved. Then one commit is made, the branch is
fast-forwarded into `main`, and `main` is pushed.

## Decisions (confirmed 2026-11-24)

1. **The consistency obligations go into the record.** Recommended: the
   record carries the consistency argument and the table of obligations
   from issue 4 (type variables, constants, `typedef`, overloading,
   `'a signed word`, `axiomatization`, oracles, recursion), each row with
   the item that discharges it, and links the issue for the details. The
   alternative is a link to issue 4 only. The table is the reason for the
   non-empty rule and for D3's opaque constants, and the record should
   stand on its own when the issue is closed or edited.
2. **Issue 6 is closed by the commit.** Recommended: the commit message
   ends with `Closes #6`, so the push to `main` closes the issue, and the
   approval of the commit message covers it. The alternative is to close it
   by hand after the push, with a comment naming the commit.
3. **The Lean check of the fix stays a gate, not a committed file.**
   Recommended: the gate elaborates the translated statement in Lean (it is
   a theorem there) and checks that the `Empty` exploit no longer
   elaborates, in a scratch file run with `lake env lean`. `lean/` stays
   the skeleton of item 2 until item 12 brings the generated modules. The
   alternative is a committed regression module in `lean/`, which `lake
   build` and later CI (item 6) would run.

All three recommended options were confirmed on 2026-11-24.

## Facts checked (`main` at d56af1d, 2026-11-24)

- `lean.rs` (362 lines) translates a canonical Dedukti statement of the
  Pure fragment with the nine rules of its doc-comment table; line 8 maps
  a type binder `x : STTfa.Set -> T` to `∀ (x : Type), T`. It rejects every
  other constant, applications of variables and Pure's equality. Its three
  tests: `nested_implications`, `meta_forall_and_type_variables` (an
  application of a variable, rejected), `rejects_unknown_constants`.
- The verifier calls `lean::statement_to_lean` (`zk/verifier/src/main.rs`
  line 111). The verifier runs on the host, not in the guest, so the guest
  image ID does not change.
- The theorem of issue 6, `(⋀x::'a. PROP P) ⟹ PROP P`, written as a
  Dedukti theorem with the proof `h => h (Pure.dummy_pattern _a__var)`,
  checks with `kocheck` against `dedukti/pure/STTfa.dk` and `Pure.dk`, and
  in the guest in execute mode (0.34 s). Its canonical statement, as the
  checker prints it:

  ```
  (_a__var : STTfa.Set -> (P__var : (STTfa.El STTfa.prop) -> (STTfa.Prf (STTfa.imp (STTfa.all _a__var (x__var : (STTfa.El _a__var) => P__var)) P__var))))
  ```

  The current rules translate it to `∀ (_a : Type) (P : Prop), (∀ (x : _a), P) → P`,
  which, as a Lean axiom, proves `False` at `Empty` (issue 6).
- In Lean 4.28 the planned translation,
  `∀ (_a : Type) [Nonempty _a] (P : Prop), (∀ (x : _a), P) → P`, is a
  theorem (`fun _ _ _ h => h Classical.ofNonempty`, depending only on
  `Classical.choice`), and an axiom with that statement cannot be applied
  at `Empty`: "failed to synthesize instance of type class Nonempty Empty".
- The rules G1 to G6 are named in roadmap item 4 only, and written
  nowhere in the repository. Their draft from the roadmap's planning
  (2026-11-20):
  - G1 Pure: `prop` to `Prop`, `⟹` to `→`, `⋀` to `∀`, `≡` to `=`;
  - G2 HOL logic: `bool` to `Prop` (classical), `Trueprop` dropped, `=`
    to `=`, `⟶` to `→`, `∀ ∃ ¬ ∧ ∨` to the same, `SOME` to
    `Classical.epsilon`;
  - G3 types: `'a ⇒ 'b` to `α → β`, a type variable to
    `(α : Type) [Nonempty α]`;
  - G4 typedefs: a subtype `{x // p x}` by default (no axiom), or a mapped
    Lean type with a proved bijection;
  - G5 mapped types: `nat`, `int`, `list`, `option`, `×`, `set`, `real` to
    `Nat`, `Int`, `List`, `Option`, `×`, `Set`, `ℝ`, each with alignment
    lemmas proved in Lean;
  - G6 type classes: unbundled class predicates over explicit operations
    first, Mathlib classes with alignment lemmas later.

  Where the draft and the roadmap differ, the roadmap wins: D4 makes our
  translator the producer and Lambdapi a cross-check.
- Issue 4 gives the consistency argument (HOL's standard model, Isabelle's
  definitional mechanisms, Lean's set-theoretic model) and a table of nine
  obligations; its first row is this item's fix.
- `zk/README.md` step 4 of the verifier says the statement translates into
  Lean with `verifier/src/lean.rs`; `README.md` and `CLAUDE.md` describe
  trust item 5 (the Lean statement translation) without naming where its
  rules are recorded.

## Refinements (2026-11-24, during implementation)

- **R1. A type binder without a name is rejected.** The canonical form
  can print a non-dependent product `STTfa.Set -> T`, which the old rules
  turned into `Type → T`. `[Nonempty x]` needs a name, so `lean.rs`
  rejects such a binder, with a unit test. The exporter names every type
  variable (`_a__var`), and in the Pure encoding `STTfa.Set` binders occur
  only at the head of a statement, so no statement we expect is lost.
- **R2. Two more rules of D3 from issue 4.** Issue 4's proposed actions
  for this item also ask for the rule "two distinct Isabelle types never
  become equal in Lean" and for alignment of a recursive constant as a
  bridge theorem, restricted to the domain for a partial function. Both
  are in the soundness rule of the record (rules 4 and 5), under
  decision 1.
- **R3. Gate 3 also checks `two_type_variables`:** its output, as a
  `theorem` with the proof
  `fun _ _ _ _ _ h => h Classical.ofNonempty Classical.ofNonempty`,
  elaborates and depends only on `Classical.choice`.
- **R4. Small edits beyond the listed ones:** the layout line of
  `CLAUDE.md` names `EMBEDDING_DECISIONS.md`, and the README sentence on
  how the embedding rules grow for HOL links the record.
- **R5. A test for the two rules no test covered.** The rows
  `STTfa.El (STTfa.arr a b)` and the unnamed premise `S -> T` had no
  positive test, but the record says each `in lean.rs` rule has one. The
  new test `function_types_and_premises` covers both, and gate 3
  elaborates its output as a theorem.
- **R6. No name capture (review round 1).** `lean.rs` drops the `__var`
  suffix, so the Dedukti variables `P` and `P__var` both became `P`: the
  valid statement `(P : El prop -> Prf (imp P (all prop (P__var => P))))`
  translated to `∀ (P : Prop), P → ∀ (P : Prop), P`, which proves
  `False`. The bug predates this item. A binder whose Lean name is
  already that of a variable in scope is now rejected (`binder_name`),
  with the test `rejects_name_capture`; the doc comment and the record
  state the rule.
- **R7. Record changes from review round 1.** A typedef becomes a fresh
  Lean structure around a subtype, never a bare subtype, so two typedefs
  with the same carrier stay distinct (D3 rule 4). A theorem's axiom is
  receipt-backed only when the theorem itself has status `receipt`
  (status is per declaration, roadmap item 12); before that it is an
  outstanding assumption shown in the axiom report. The domain
  restriction of a bridge applies to `function`, not to
  `partial_function`, which keeps its mode's fixed point. Item 8 decides
  and item 11 implements the typedef, overloading and HOL
  `axiomatization` rows. The seL4 `axiomatization` examples are
  `irq_oracle_max_irq` and `dmo_read_stval_reads_respects`
  (`init_refinement_C_axiom` is a locale assumption, not an
  axiomatization). The consistency argument names its premise that the
  structural rules are trusted. The record gives the proof of the issue
  6 theorem that uses no axiom, `fun _ ne _ h => ne.elim h`, and gate 3
  checks it beside the `Classical.ofNonempty` proof.
- **R8. Record changes from review round 2.** `'a set` becomes a fresh
  Lean type bridged to `Set α`, never `Set α` itself, since `Set α` is
  `α → Prop` and `nat set` and `nat ⇒ bool` would otherwise be one Lean
  type (D3 rule 4, G5, and a row of the obligations table). Receipt
  backing is per declaration, not per theory. Found while checking the
  first: Pure's `prop` and HOL's `bool` both become `Prop`; D3 rule 4
  records this as its one exception, safe while no constant is
  overloaded at `prop`, which item 8 checks.
- **Fact checked:** a variable named `Nonempty` cannot change what
  `[Nonempty x]` means. Lean 4.28 rejects
  `∀ (Nonempty : Prop) (a : Type) [Nonempty a], True` ("Function expected
  at Nonempty"), so such a statement fails to compile; it is not
  silently weakened.
- **Fact checked:** `(7 : Int) / -2` is `-3` in Lean 4.28 and
  `Int.fdiv 7 (-2)` is `-4`, Isabelle's `7 div -2`; the record uses this
  as D3's `div` example.

## Scope

1. **`zk/verifier/src/lean.rs`:**
   - a type binder `x : STTfa.Set -> T` translates to
     `∀ (x : Type) [Nonempty x], T`. The `Lean` enum gains a type binder
     that carries its instance, and `print` writes each type binder as
     `(x : Type) [Nonempty x]`, never merged with a neighbour;
   - the doc-comment table gets the new row and says that the rules are
     recorded, with their reasons, in `docs/EMBEDDING_DECISIONS.md`;
   - new unit tests:
     - `type_variables_are_nonempty`, on the checked statement above,
       expecting `∀ (_a : Type) [Nonempty _a] (P : Prop), (∀ (x : _a), P) → P`;
     - `two_type_variables`, a statement with two type binders, so that
       they are not merged;
     - `rejects_type_binder_without_a_name` (refinement R1);
     - `function_types_and_premises` (refinement R5);
     - `rejects_name_capture` (review round 1, R6);
   - the three existing tests are unchanged.
2. **`docs/EMBEDDING_DECISIONS.md`** (new):
   - what the file is, the status words it uses (`in lean.rs`, or
     `planned` with the item that implements it), and how a rule changes
     (this file, the `lean.rs` table and a unit test in the same commit;
     the Lean files of earlier stages are regenerated, and their receipts
     stay valid, decision D8);
   - **the soundness rule (D3):** opaque constants with receipt-backed
     defining equations; a mapping to an existing Lean constant or type
     only with a Lean proof that it satisfies the Isabelle definition
     (the `div` example); non-empty type binders; no Lean axioms beyond
     `propext`, `Classical.choice` and `Quot.sound`, the receipt-backed
     axioms and the listed seL4 assumptions;
   - **the consistency obligations** (decision 1): the argument and the
     table of issue 4, each row with the item that discharges it;
   - **the general rules G1 to G6**, as drafted above, each part marked
     `in lean.rs` or `planned (item N)`;
   - **the interpretation table**: Dedukti form, Isabelle meaning, Lean
     form, rule, status, trusted or proved, alignment lemma. Its rows are
     the nine rules of `lean.rs` (the type binder with `Nonempty`), then
     the planned rows that issue 6 and the roadmap name: `Pure.eq` (`≡`)
     to `=` (item 11), `HOL.type_class a` to `Nonempty a` (item 11), an
     Isabelle constant to an `opaque` Lean constant (item 11), `nat` to
     `Nat` with its alignment (item 13), `'a::len word` to a type bridged
     to `BitVec` (item 25);
   - **why `Nonempty` and `Type`:** `Nonempty` is a proposition, so the
     axiom asserts no data Isabelle does not have (unlike `Inhabited`);
     binders range over `Type`, where every Isabelle type lands, which is
     weaker, so safer, than `Type u`;
   - **per-theory notes:** the format, and none yet (they start with
     item 12).
3. **`README.md`:** S0 is at 4 of 6; the "Now" line names item 5 (which
   waits for Isabelle2025-2 to be installed), then item 6; the Documents
   table gains a row for `docs/EMBEDDING_DECISIONS.md`; trust item 5 says
   that the translation rules are recorded there.
4. **`CLAUDE.md`:** the opening line names `docs/EMBEDDING_DECISIONS.md`
   among the documents to read; trust item 5 says where the rules are
   recorded.
5. **`zk/README.md`:** verifier step 4 names the rules file.
6. **`docs/ROADMAP.md`:** item 4 is ticked, with a link to this plan.
7. This plan is updated in place with any refinement.

Out of scope:
- implementing `≡`, G2, G4, G5, G6, `HOL.type_class` and opaque constants
  (item 11), alignments (item 13 on), the Lean modules (item 12);
- the `demo` branch, which keeps the old rule for its single axiom that
  has no type binder;
- the guest, the checker, the host and the policy.

## Commits

1. **Make type variables non-empty in Lean and record the embedding
   rules.** Changes 1 to 7. The message ends with `Closes #6` (decision 2).

## Interface

- **Frozen:** `lean::statement_to_lean(&str) -> Result<String, String>`;
  the verifier's command line; everything in `zk/` outside `lean.rs`
  (tests aside), so the guest image ID stays `42ce92e3…`; the `demo`
  branch.
- **Changed on purpose:** the Lean text of every statement with a type
  binder, which gains `[Nonempty x]`. No receipt on `main` has one.
- **Free:** the wording of the record outside the rules and the table.

## Stop conditions

Done when:

- `docs/EMBEDDING_DECISIONS.md` exists and the README links it;
- every rule `lean.rs` applies is in its interpretation table (gate 4);
- `type_variables_are_nonempty` passes;
- issue 6 is closed (by the push, decision 2).

## Gates

1. **Tests.** `cargo test -p verifier` passes, with the five new tests;
   `cargo test --release -p zk-checker` still passes.
2. **Guest unchanged.** `zk/execute.sh` passes in the main checkout, and
   the image ID is still `42ce92e3…` with 27,236,641 cycles.
3. **The fix in Lean.** In a scratch file run with `lake env lean` in
   `lean/`, with the statement exactly as the new test expects it:
   - as a `theorem` with the proof `fun _ _ _ h => h Classical.ofNonempty`
     it elaborates, and `#print axioms` lists only `Classical.choice`;
   - as an `axiom`, applying it at `Empty` fails with "failed to synthesize
     ... Nonempty Empty";
   - the `nested_implications` output elaborates as a `Prop`;
   - the three rejection tests have no Lean text to check; their Rust
     assertions are the whole check;
   - controls: the old rule's statement and the captured statement of R6
     (`∀ (P : Prop), P → ∀ (P : Prop), P`) both prove `False` as axioms.
4. **Record and code agree.** A scan of `lean.rs`'s doc-comment table and
   the interpretation table finds every `lean.rs` row in the record,
   marked `in lean.rs`, with the same Lean form; and no row marked
   `in lean.rs` that `lean.rs` lacks.
5. **Docs.** The link and path check of items 2 and 3 passes on every
   Markdown file of the repository.
6. **Prose and standalone.** New prose has no contractions and no
   em-dashes; the changed files hold no absolute local paths.
7. **Scope.** `git diff --stat main` touches only `zk/verifier/src/lean.rs`,
   `zk/README.md`, `docs/`, `README.md` and `CLAUDE.md`.

## Reuse audit

- **`lean.rs`'s `Lean` enum and `print`:** EXTEND with a type binder that
  carries its instance.
- **Lean's `Nonempty` and `Classical.ofNonempty`** (core): REUSE-AS-IS.
  `Inhabited` was considered and rejected: it is data, not a proposition.
- **The G1 to G6 draft** of the roadmap's planning: adopted into the
  record, with the repository's decisions taking precedence.
- **Issue 4's consistency table:** REUSE, copied with a link (decision 1).
- **Prior art for the non-empty rule:** isabelle_dedukti's Rocq output
  (types as records that carry an element) and hol2dk's Rocq output make
  the same choice; Logipedia's Lean exporter (Thiré, LFMTP 2018) quantified
  over `Type` without it, the gap issue 6 describes. No Lean 4 translator
  to reuse was found (issue 4).
- **Lambdapi `stt_lean`** (D4's cross-check, item 14): not used here;
  item 14 compares its output with ours.
- **The test harness:** the existing `#[cfg(test)] mod tests` of
  `lean.rs`; no new harness.
