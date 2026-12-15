# Embedding decisions

How an Isabelle statement becomes a Lean statement. Decision D3 of the
[roadmap](ROADMAP.md#decisions-2026-11-20) chooses a shallow embedding
with proved alignments; this file records its rules. The translator
[`zk/verifier/src/lean.rs`](../zk/verifier/src/lean.rs) applies the rules
marked `in lean.rs`; the others are decided and wait for the roadmap item
named beside them.

The translation is trust item 5 of the [README](../README.md#what-has-to-be-trusted):
a checked theorem is only as good as the Lean statement it becomes. A rule
that lets Lean prove something Isabelle does not breaks the whole
library, so each rule below says why it is sound.

## How to read this file

Status words:

- `in lean.rs`: the translator applies the rule today, and a unit test in
  `lean.rs` covers it.
- `planned (item N)`: the rule is decided, and roadmap item N implements
  it.

Each row of the [interpretation table](#interpretation-table) is also
**trusted** or **proved**:

- **trusted**: the rule is read and reviewed, and nothing in Lean checks
  it. Every structural rule (binders, `⟹`, `⋀`) is trusted.
- **proved**: the row maps an Isabelle constant or type to an existing
  Lean one, and a Lean proof shows that the Lean one satisfies the
  Isabelle definition. The proof is the row's alignment lemma.

How a rule changes: one commit updates this file, the table in the doc
comment of `lean.rs` and a unit test in `lean.rs`. The unit test
`doc_table_matches_record` in `lean.rs`, which runs in CI, is a
documentation check: it fails unless the rows marked `in lean.rs` below
equal that table. What the code does is checked by the other unit tests
of `lean.rs`. The Lean modules of the
stages already translated are then regenerated. Their receipts stay
valid, because a receipt attests the Dedukti statement, not its Lean text
(decision D8 keeps receipt details out of the Lean files).

## The soundness rule (D3)

Lean must not prove anything Isabelle does not. The translation obeys
these rules:

1. **Constants are opaque.** An Isabelle constant becomes an `opaque`
   Lean constant, not an `axiom`, so Lean checks that its type is
   inhabited. Its defining equations and the theorems about it come in
   as axioms, each receipt-backed once its own status is `receipt`.
   `planned (item 11)`
2. **A mapping needs a proof.** A constant or type is mapped to an
   existing Lean one (`nat` to `Nat`) only with a Lean proof that the Lean
   one satisfies the Isabelle definition. The danger: Isabelle's `div` on
   `int` rounds down and Lean's `Int` division is Euclidean, so
   `7 div -2` is `-4` in Isabelle and `(7 : Int) / -2` is `-3` in Lean.
   Mapping one to the other would turn the Isabelle theorem into a false
   Lean axiom, and Lean would prove `False`. `planned (item 13 on)`
3. **Type variables are non-empty.** Every type binder of a statement and
   every type parameter of a constant carries `[Nonempty α]`, because
   Isabelle types are never empty and its proofs rely on it
   ([issue 6](https://github.com/Beneficial-AI-Foundation/zk-isabelle/issues/6)).
   `in lean.rs` for the binders of a statement; `planned (item 11)` for
   type parameters and for the premise `HOL.type_class a`.
4. **Distinct types stay distinct.** Two distinct Isabelle types never
   become equal in Lean. Overloaded constants take different values at
   different types; if the two types were one Lean type, the two values
   would be equal and Lean would prove `False`. Isabelle generates an
   overloaded `typerep` for every typedef and proves that the `typerep`s
   of `'a word` and `'a signed word` differ, so the two cannot both become
   `BitVec n`. For the same reason a typedef becomes a fresh Lean type
   (G4), never a bare subtype: two typedefs with the same carrier would
   otherwise be one Lean type. And `'a set`, a type of its own in
   Isabelle (`typedecl 'a set`), becomes a fresh Lean type bridged to
   `Set α`, never `Set α` itself: `Set α` is `α → Prop`, so `nat set`
   and `nat ⇒ bool` would be one Lean type. One exception is allowed:
   Pure's `prop` and HOL's `bool` both become `Prop` (G1, G2). It is
   safe while no constant is overloaded at `prop`, which is not of HOL's
   sort `type`, so no class instance can be made at it; item 8's
   classification of the overloaded definitions checks that.
   `planned (items 8, 11, 22 and 25)`
5. **A recursive constant is aligned by a bridge theorem.** Isabelle's
   function package defines a recursive function from a graph and a
   recursion relation, so its translation is an opaque constant with its
   checked equations and induction rule as axioms. An alignment with a
   native Lean function `g` is then a theorem: `f = g` for a total
   function, proved from those equations and that induction rule, and
   `∀ x, f_dom x → f x = g x` for a partial function defined with
   `function`, which holds only on the domain. Outside its domain such a
   function takes an unspecified value, so it is never replaced by a Lean
   definition. A `partial_function` is different: it is a fixed point
   with unconditional equations, whose value where the recursion does not
   terminate depends on its mode (`None` in `option` mode, `undefined` in
   `tailrec` mode); its bridge keeps that fixed point and those
   equations. `planned (items 13, 33 and 36)`
6. **No other axioms.** A translated module depends only on `propext`,
   `Classical.choice` and `Quot.sound`, on one axiom per translated
   theorem, and on seL4's own axiomatizations, which are listed as seL4
   assumptions and never receipt-backed (items 32 and 36). Status is per
   declaration: a theorem's axiom is receipt-backed only when its
   statement is in the interface that a verified receipt attests (status
   `receipt`). Until then (status `translated` or `checked`) it is an
   outstanding assumption, and the axiom report of item 12 shows its
   status. A theory's status is the lowest of its declarations' and does
   not decide theirs. The Lean files do not change when a receipt
   arrives (decision D8). HOL's
   own axioms, which item 8 classifies, are proved in Lean for their
   mapping, or added to the seL4 assumptions' list with a reason.
   `planned (items 8, 11 and 12)`

## Consistency

The argument, from
[issue 4](https://github.com/Beneficial-AI-Foundation/zk-isabelle/issues/4):

- HOL has a standard model in which types are non-empty sets (Pitts,
  "The HOL Logic", in Gordon and Melham 1993).
- Isabelle's definitional mechanisms, overloading included, are
  consistent given the kernel's checks (Kunčar and Popescu, ITP 2015,
  JAR 2019, ESOP 2017).
- Lean with `propext`, choice and quotients has a set-theoretic model
  (Carneiro, "The Type Theory of Lean", 2019).
- Interpret every opaque constant by its HOL model, and justify every
  mapping to a Lean constant by an alignment proof. Every translated
  axiom then holds in the model, and so does every checked theorem.
- The argument reads a translated statement through the structural
  rules (G1 to G3), which send HOL's connectives and binders to the
  corresponding set-theoretic constructions. Those rules are trusted,
  not proved: they are the premise that a Lean statement means its
  Isabelle statement.

The argument holds only if each of these obligations is met. The last
column names the item that discharges it. The table is issue 4's, with
three refinements: a typedef never becomes a bare subtype, `'a set`
never becomes `Set α` itself, and the domain restriction applies to
`function`, not to `partial_function`.

| HOL feature | Lean target | Obligation | If violated | Discharged by |
| --- | --- | --- | --- | --- |
| Type variable | `(α : Type) [Nonempty α]` | `Nonempty` on every type binder and type parameter | `Pure.dummy_pattern` or `undefined` at `Empty` proves `False` (issue 6) | item 4 for the binders of a statement (`lean.rs`); item 11 for type parameters and `HOL.type_class` |
| Constants | `opaque` rather than `axiom` | Lean checks that the type is inhabited | `axiom undefined : {α : Type} → α` proves `False` | item 11 |
| `bool`, `If`, `undefined`, `Eps`, `The` | `Prop`, classical `ite`, opaque or `Classical.epsilon` | uses `propext` and choice, both available | safe once `Nonempty` is present | item 11 |
| `typedef` | opaque type with a conditional axiom, or a fresh structure around a subtype | prove `type_definition Rep Abs A` for a mapped type; keep two typedefs with the same carrier apart | a mismatched carrier proves `False`; a bare subtype makes two typedefs one Lean type | item 8 decides, item 11 implements; item 13 on for mapped types |
| Overloaded constants, instances | one polymorphic constant plus axioms per type | two distinct Isabelle types never become equal in Lean | `c[t1] = 0` and `c[t2] = 1` at one Lean type prove `False` | item 8 decides, item 11 implements |
| `'a set` | a fresh structure around `α → Prop`, bridged to `Set α` | do not identify `'a set` with `'a ⇒ bool` | the two types' `typerep`s differ, so mapping both to `α → Prop` proves `False` | item 22 |
| `'a::len word` | an opaque `word α` with a bridge to `BitVec (len α)` | do not identify `'a signed word` with `'a word` | the two types' `typerep`s are proved different, so mapping both to `BitVec n` proves `False` | item 25 |
| `axiomatization` (for example `irq_oracle_max_irq` in `ExecSpec.MachineTypes`, `dmo_read_stval_reads_respects` in `InfoFlow.ArchArch_IF`) | Lean axioms listed as seL4 assumptions | recorded, not receipt-backed | inconsistent only if Isabelle's are | item 8 decides for HOL; items 32 and 36 for seL4 |
| Oracles, `sorry`, `by eval` | none | the exporter must refuse them, and they must be reproved | a theorem missing without notice | item 7 (it reuses the first slice's check that rejects oracles and missing proof terms); item 32 (`upto0_7_def`) |
| `function`, `primrec`, `inductive`, `partial_function` | opaque plus axioms, optional bridge | a bridge restricted to the domain for a partial function defined with `function`; for `partial_function`, a bridge that keeps its mode's fixed point | no consistency risk | items 11 and 13; items 33 and 36 for seL4's partial functions |

## General rules

| Rule | Isabelle | Lean | Status |
| --- | --- | --- | --- |
| G1 Pure | `prop` | `Prop` | `in lean.rs` |
| | `⟹` | `→` | `in lean.rs` |
| | `⋀` | `∀` | `in lean.rs` |
| | `≡` | `=` | `planned (item 11)` |
| G2 HOL logic | `bool` | `Prop`, classically | `planned (item 11)` |
| | `Trueprop` | dropped | `planned (item 11)` |
| | `=`, `⟶` | `=`, `→` | `planned (item 11)` |
| | `∀`, `∃`, `¬`, `∧`, `∨` | `∀`, `∃`, `¬`, `∧`, `∨` | `planned (item 11)` |
| | `SOME` | `Classical.epsilon` | `planned (item 11)` |
| G3 types | `'a ⇒ 'b` | `α → β` | `in lean.rs` |
| | a type variable `'a` | `(α : Type) [Nonempty α]` | `in lean.rs` for the binders of a statement; `planned (item 11)` for type parameters and `HOL.type_class` |
| G4 typedefs | `typedef` | by default a fresh Lean structure whose one field is the subtype `{x // p x}`, which needs no axiom and keeps distinct typedefs distinct (D3 rule 4); or a mapped Lean type with a proved bijection | `planned (item 11)`, decided by item 8 |
| G5 mapped types | `nat` | `Nat` | `planned (item 13)` |
| | `int`, `list`, `option`, `×` | `Int`, `List`, `Option`, `×` | `planned (item 22)` |
| | `'a set` | a fresh Lean structure around `α → Prop`, bridged to `Set α`, so that `nat set` and `nat ⇒ bool` stay distinct (D3 rule 4) | `planned (item 22)` |
| | `'a::len word` | an opaque `word α` bridged to `BitVec` | `planned (item 25)` |
| | `real` | `ℝ` | no item: no `Real` theory is in the [theory graph](graph/graph.json) |
| G6 type classes | a class and its instances | first, unbundled class predicates over explicit operations; later, Mathlib classes with alignment lemmas | `planned (item 11)` for the first; no item yet for the second |

G2 maps HOL's logical constants to Lean's, so rule 2 of D3 applies to
it: HOL's definitions and axioms of these constants are proved in Lean
for their Lean counterparts (items 8 and 11). Every type of G5 is a
mapping in the same sense, with its alignment lemmas proved in Lean.

Where these rules and the roadmap differ, the roadmap wins. For example,
decision D4 makes `lean.rs` the producer of the Lean text and Lambdapi's
`stt_lean` a cross-check (item 14).

## Interpretation table

One row per Dedukti form the translator handles or will handle. The
Dedukti forms are those of the canonical statement the guest commits
(`STTfa.dk` and `Pure.dk`); `S`, `T` are Dedukti types, `a`, `b` Isabelle
types, `P`, `Q` propositions.

| Dedukti form | Isabelle | Lean form | Rule | Status | Trusted or proved | Alignment lemma |
| --- | --- | --- | --- | --- | --- | --- |
| `x : STTfa.Set -> T` | a type variable `'x` of the statement | `∀ (x : Type) [Nonempty x], T` | G3 | `in lean.rs` | trusted | none |
| `STTfa.El STTfa.prop` | `prop` | `Prop` | G1 | `in lean.rs` | trusted | none |
| `STTfa.El a` | the type `a` | `a` | G3 | `in lean.rs` | trusted | none |
| `STTfa.El (STTfa.arr a b)` | `a ⇒ b` | `a → b` | G3 | `in lean.rs` | trusted | none |
| `x : S -> T` | a variable `x` of the statement | `∀ (x : S), T` | G1 | `in lean.rs` | trusted | none |
| `S -> T` | a premise | `S → T` | G1 | `in lean.rs` | trusted | none |
| `STTfa.Prf P` | `P` holds | `P` | G1 | `in lean.rs` | trusted | none |
| `STTfa.imp P Q` | `P ⟹ Q` | `P → Q` | G1 | `in lean.rs` | trusted | none |
| `STTfa.all a (x : S => P)` | `⋀x::a. P` | `∀ (x : a), P` | G1 | `in lean.rs` | trusted | none |
| `Pure.eq a x y` | `x ≡ y` | `x = y` | G1 | `planned (item 11)` | proved | Pure's equality axioms (`reflexive`, `symmetric`, `transitive`, `equal_intr`, `equal_elim`, `abstract_rule`, `combination`) as Lean theorems about `=` |
| the premise `HOL.type_class a` | `'a::type` | `Nonempty a` | G3 | `planned (item 11)` | trusted | none |
| an Isabelle constant `c` | `c` | `opaque c`, with its defining equations as axioms (each receipt-backed at status `receipt`) | D3 rule 1 | `planned (item 11)` | trusted | none |
| the type `nat` | `nat` | `Nat` | G5 | `planned (item 13)` | proved | `nat`'s constructors, recursion equations and induction rule hold for `Nat` |
| the type `'a::len word` | `'a word` | an opaque `word α` bridged to `BitVec (len α)` | G5 | `planned (item 25)` | proved | the bridge to `BitVec`, keeping `'a signed word` apart (D3 rule 4) |

The Dedukti names of HOL's constants and types are fixed by the export of
item 7; the planned rows name them by their Isabelle names until then.

Two more rules of `lean.rs`, about names and printing:

- Variable names lose the `__var` suffix the exporter adds. A binder
  whose Lean name is already that of a variable in scope (`P__var` inside
  `P`) is rejected: the inner binder would capture the outer variable.
  The valid statement with a variable `P` and, under it, a bound `P__var`
  that it does not use, `P ⟹ (⋀P__var. P)`, would otherwise become
  `∀ (P : Prop), P → ∀ (P : Prop), P`, which proves `False`. The checked
  files are private, so their names need not follow the exporter's.
- Consecutive binders with the same type are merged, as in
  `∀ (A B C : Prop), ...`. A type binder is never merged: each is printed
  as `(x : Type) [Nonempty x]`.

`lean.rs` rejects every other form: other constants, applications of
variables, Pure's equality, a named proof premise
(`h : STTfa.Prf P -> T`), a type binder without a name, and a binder that
would capture a variable in scope. A rejected statement has no Lean
translation, and the verifier refuses its receipt.

## Why `Nonempty` and `Type`

- **`Nonempty`, not `Inhabited`.** `Nonempty α` is a proposition: the
  binder adds the one fact Isabelle assumes about every type, and any two
  instances are equal. `Inhabited α` carries a chosen element, which is
  data that Isabelle does not have. With `Nonempty`, the theorem of
  issue 6, `(⋀x::'a. PROP P) ⟹ PROP P`, is provable in Lean without
  any axiom (`fun _ ne _ h => ne.elim h`), and its axiom can no longer be
  applied at `Empty`.
- **An instance binder.** `[Nonempty α]` lets Lean find the instance when
  the axiom is used at a concrete type, as it does for `Nat` or for
  functions into a non-empty type.
- **`Type`, not `Type u`.** Every type the translation produces has type
  `Type`: type variables, `Prop` (since `Prop : Type`), functions between
  such types, and
  the planned mapped types and subtypes over them. An axiom that quantifies
  over `Type` asserts less than one that quantifies over every universe,
  so it is the safer choice.

Prior work makes the same choice: isabelle_dedukti's Rocq output and
hol2dk's Rocq output represent types as records that carry an element.
Logipedia's Lean exporter (Thiré, LFMTP 2018) quantified over `Type`
without it, the gap issue 6 describes.

## Per-theory notes

Each translated theory gets a note here when it needs one: a mapping
specific to the theory, or an exception to the rules above. The format:

```
### <Session>.<Theory>

- Mapped: <Isabelle constant or type> to <Lean counterpart>, alignment
  lemma <name>.
- Exceptions: <what differs from the general rules, and why>.
- Left out: <theorems without a Lean axiom, and why>.
```

None yet. The notes start with item 12, the first Lean modules.
