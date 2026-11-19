import ZkIsabelle.Imported

/-!
# Using the Isabelle theorem in Lean

`isa_ZK_Demo_imp_distrib` is the lemma `imp_distrib` of the Isabelle
session `ZK_Demo`, imported as an axiom. Lean never sees its proof: the
Lake build verifies the RISC Zero receipt instead (see `lakefile.lean`).

`#guard_msgs` makes the build fail if a corollary starts to depend on
anything else.
-/

/-- A hypothesis shared by two premises: from `P → Q → R` and `P → Q`,
conclude `P → R`. -/
theorem shared_hypothesis {P Q R : Prop} (h₁ : P → Q → R) (h₂ : P → Q) : P → R :=
  isa_ZK_Demo_imp_distrib P Q R h₁ h₂

/-- Contraction: a hypothesis used twice can be supplied once. -/
theorem contraction {P Q : Prop} (h : P → P → Q) : P → Q :=
  isa_ZK_Demo_imp_distrib P P Q h id

/-- info: 'contraction' depends on axioms: [isa_ZK_Demo_imp_distrib] -/
#guard_msgs in
#print axioms contraction

/-- Mixed with classical reasoning: case split on `P`. The axioms are the
Isabelle one and Lean's three standard ones. -/
theorem cases_on {P Q R : Prop} (h₁ : P → Q → R) (h₂ : P → Q) (h₃ : ¬P → R) : R :=
  (Classical.em P).elim (shared_hypothesis h₁ h₂) h₃

/--
info: 'cases_on' depends on axioms: [isa_ZK_Demo_imp_distrib, propext, Classical.choice, Quot.sound]
-/
#guard_msgs in
#print axioms cases_on
