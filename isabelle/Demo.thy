theory Demo
  imports Pure
begin

text \<open>
  Distribution of meta-implication over itself, stated and proved in Pure
  alone. The statement uses only \<open>\<Longrightarrow>\<close> over propositions, so its Lean
  counterpart is \<open>(A \<rightarrow> B \<rightarrow> C) \<rightarrow> (A \<rightarrow> B) \<rightarrow> A \<rightarrow> C\<close> for
  \<open>A B C : Prop\<close>.
\<close>

lemma imp_distrib:
  assumes abc: "PROP A \<Longrightarrow> PROP B \<Longrightarrow> PROP C"
    and ab: "PROP A \<Longrightarrow> PROP B"
    and a: "PROP A"
  shows "PROP C"
proof -
  from a have b: "PROP B" by (rule ab)
  from a b show "PROP C" by (rule abc)
qed

text \<open>
  Build-time check that the proof term of \<open>imp_distrib\<close> is recorded.
  The session fails to build if:
  \<^item> the theorem depends on an oracle (this covers \<open>sorry\<close>);
  \<^item> any theorem node in its derivation carries no recorded proof term.
  The derivation includes the nodes of \<open>imp_distrib\<close> itself, so the second
  item also catches a build without proof recording: the outermost node
  is then a reference to an inner node whose proof is \<^ML>\<open>MinProof\<close>.
  A failed proof also fails the build, because \<^ML>\<open>Thm.proof_body_of\<close>
  joins the proof. The ML block prints the statement, the full proof term,
  the theorems it depends on and the axioms it uses to the build log.
\<close>

ML \<open>
  local
    val thm = @{thm imp_distrib};
    val body = Thm.proof_body_of thm;
    val prf = Thm.reconstruct_proof_of thm;

    val oracles = Thm_Deps.all_oracles [thm];

    fun dep_label serial name =
      (if Thm_Name.is_empty name then "(unnamed)" else Thm_Name.print name) ^
      " #" ^ string_of_int serial;
    val deps =
      Proofterm.fold_body_thms
        (fn {serial, thm_name, body, ...} =>
          cons (dep_label serial thm_name, Proofterm.proof_of body))
        [body] [];
    val unrecorded_deps =
      map_filter (fn (label, MinProof) => SOME label | _ => NONE) deps;

    val axioms =
      Proofterm.fold_proof_atoms true
        (fn PAxm (name, _, _) => insert (op =) name | _ => I)
        [prf] [];

    (* For printing: expand every theorem node of this theory and every
       unnamed node, and keep theorems of Pure as named references. *)
    val this_theory = Context.theory_long_name @{theory};
    fun expand_local ({theory_name, thm_name, ...}: Proofterm.thm_header) =
      if theory_name = this_theory orelse Thm_Name.is_empty (#1 thm_name)
      then SOME Thm_Name.none else NONE;
    val expanded =
      Proofterm.expand_proof @{theory} expand_local prf
      |> Proofterm.rewrite_proof @{theory} ([], Proof_Rewrite_Rules.rprocs true)
      |> Proofterm.no_thm_proofs;

    fun commas_or_none [] = "(none)"
      | commas_or_none xs = commas xs;
  in
    val _ =
      if null oracles then ()
      else error "imp_distrib depends on an oracle";
    val _ =
      if null unrecorded_deps then ()
      else
        error ("imp_distrib has derivation nodes without recorded proof terms: " ^
          commas unrecorded_deps);
    val _ =
      writeln ("imp_distrib: " ^ Syntax.string_of_term @{context} (Thm.prop_of thm));
    val _ =
      writeln ("full proof term:\n" ^
        Pretty.string_of (Proof_Syntax.pretty_proof @{context} expanded));
    val _ =
      writeln ("depends on theorems: " ^ commas_or_none (rev (map #1 deps)));
    val _ = writeln ("uses axioms: " ^ commas_or_none axioms);
  end
\<close>

end
