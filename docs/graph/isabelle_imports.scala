/*
 * Isabelle's own import graph for the theory graph check (roadmap item 3).
 *
 *     L4V_ARCH=RISCV64 isabelle scala isabelle_imports.scala L4V_DIR SESSION...
 *
 * Loads the session structure of Isabelle and of L4V_DIR, computes the
 * dependencies of the given sessions with Sessions.deps (what
 * `isabelle build` does before it builds anything), and prints one line per
 * theory that Isabelle loads for them:
 *
 *     THEORY <tab> FILE <tab> IMPORT IMPORT ...
 *
 * THEORY and IMPORT are Isabelle's theory names (global theories such as
 * Main are unqualified); FILE is the theory file. Errors of the dependency
 * computation are printed as lines starting with "*** ", and the exit code
 * is then 1.
 */

import isabelle._

object Isabelle_Imports {
  def main(args: Array[String]): Unit = {
    val l4v = args(0)
    val sessions = args.toList.drop(1)
    val options = Options.init()
    val structure = Sessions.load_structure(options, dirs = List(Path.explode(l4v)))
    val deps = Sessions.deps(structure.selection(Sessions.Selection(sessions = sessions)))

    val files = scala.collection.mutable.Map.empty[String, String]
    val imports = scala.collection.mutable.Map.empty[String, List[String]]
    val errors = scala.collection.mutable.ListBuffer.empty[String]
    for ((_, base) <- deps.session_bases) {
      errors ++= base.errors
      for ((name, _) <- base.used_theories) files(name.theory) = name.node
      val graph = base.loaded_theories
      for (thy <- graph.keys) imports(thy) = graph.imm_preds(thy).toList.sorted
    }
    for (thy <- imports.keys.toList.sorted) {
      println(thy + "\t" + files.getOrElse(thy, "") + "\t" + imports(thy).mkString(" "))
    }
    for (e <- errors.distinct) println("*** " + e)
    sys.exit(if (errors.isEmpty) 0 else 1)
  }
}
