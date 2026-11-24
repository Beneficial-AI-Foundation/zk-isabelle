//! Verifier: accept or reject a receipt from the Kontroli guest, and bind a
//! Lean axiom to it.
//!
//! The verifier
//! 1. verifies the receipt against the pinned guest image ID (dev-mode
//!    receipts are always rejected);
//! 2. checks the journal against a reviewed policy: the prelude files and
//!    their hashes, `eta`, the exact list of declarations without a body
//!    and the exact list of rewrite rules, so that the private files add no
//!    axiom and no rule;
//! 3. checks that the journal names the expected theorem;
//! 4. translates the Dedukti statement into a Lean proposition;
//! 5. with `--lean-file`, generates the Lean file that states the theorem
//!    as an axiom and compares it byte for byte with the file on disk
//!    (or writes it, with `--write`). The generated file records the
//!    SHA-256 of the receipt, so replacing the receipt, even by another
//!    valid one, changes the expected file.
//!
//! Exit status 0 means accepted; anything else means rejected.

mod lean;

use std::path::{Path, PathBuf};

use anyhow::{bail, ensure, Context, Result};
use clap::Parser;
use risc0_zkvm::sha::Digest;
use risc0_zkvm::{Receipt, VerifierContext};
use serde::Deserialize;
use sha2::{Digest as _, Sha256};
use zk_core::{Declaration, FileDigest, Journal, RewriteRule};

#[derive(Parser)]
#[command(about = "Verify a Kontroli guest receipt and bind a Lean axiom to it")]
struct Cli {
    /// Receipt file (bincode), as written by `host prove`
    #[arg(long)]
    receipt: PathBuf,
    /// File holding the expected guest image ID in hexadecimal
    #[arg(long)]
    image_id: PathBuf,
    /// Policy file (JSON): prelude hashes, allowed declarations and rules
    #[arg(long)]
    policy: PathBuf,
    /// Expected qualified name of the theorem, for example Pure.protectD
    #[arg(long)]
    theorem: String,
    /// Lean file that states the theorem as an axiom
    #[arg(long, requires = "lean_axiom")]
    lean_file: Option<PathBuf>,
    /// Name of the Lean axiom
    #[arg(long)]
    lean_axiom: Option<String>,
    /// Write the Lean file instead of comparing it
    #[arg(long, requires = "lean_file")]
    write: bool,
}

/// What the verifier accepts besides checked proofs.
#[derive(Deserialize)]
struct Policy {
    /// Files that must come first, in this order, with these hashes.
    prelude: Vec<FileDigest>,
    /// Whether conversion may be checked modulo eta.
    eta: bool,
    /// The exact list of declarations without a body.
    declarations: Vec<Declaration>,
    /// The exact list of rewrite rules.
    rules: Vec<RewriteRule>,
}

fn main() {
    if let Err(e) = run(Cli::parse()) {
        eprintln!("REJECTED: {:#}", e);
        std::process::exit(1);
    }
}

fn run(cli: Cli) -> Result<()> {
    let receipt_bytes = std::fs::read(&cli.receipt).with_context(|| format!("reading {}", cli.receipt.display()))?;
    let receipt: Receipt = bincode::deserialize(&receipt_bytes).context("the receipt file is not a receipt")?;
    let image_id_hex = std::fs::read_to_string(&cli.image_id)
        .with_context(|| format!("reading {}", cli.image_id.display()))?
        .trim()
        .to_string();
    let image_id: Digest = hex::FromHex::from_hex(&image_id_hex).context("the image ID is not 32 bytes of hexadecimal")?;

    // 1. The receipt: a real proof that the guest with this image ID halted
    //    successfully and committed this journal.
    receipt
        .verify_with_context(&VerifierContext::default().with_dev_mode(false), image_id)
        .map_err(|e| anyhow::anyhow!("the receipt does not verify against image ID {}: {}", image_id_hex, e))?;
    let journal: Journal = receipt.journal.decode().context("the journal does not decode")?;

    // 2. The policy.
    let policy: Policy = serde_json::from_str(
        &std::fs::read_to_string(&cli.policy).with_context(|| format!("reading {}", cli.policy.display()))?,
    )
    .context("the policy file is not valid")?;
    check_policy(&journal, &policy)?;

    // 3. The theorem.
    ensure!(
        journal.theorem == cli.theorem,
        "the receipt is about {}, not {}",
        journal.theorem,
        cli.theorem
    );

    // 4. The Lean statement.
    let lean_statement = lean::statement_to_lean(&journal.statement)
        .map_err(|e| anyhow::anyhow!("no Lean translation for the statement: {}", e))?;

    let receipt_sha256 = hex::encode(Sha256::digest(&receipt_bytes));
    println!("receipt:     {} ({} bytes, SHA-256 {})", cli.receipt.display(), receipt_bytes.len(), receipt_sha256);
    println!("image ID:    {}", image_id_hex);
    for f in &journal.files {
        println!("file:        {} {}", f.sha256, f.name);
    }
    println!("theorem:     {}", journal.theorem);
    println!("statement:   {}", journal.statement);
    println!("lean:        {}", lean_statement);

    // 5. The Lean file.
    if let (Some(path), Some(axiom)) = (&cli.lean_file, &cli.lean_axiom) {
        let expected = lean_file(&cli, &journal, &image_id_hex, &receipt_sha256, axiom, &lean_statement);
        if cli.write {
            std::fs::write(path, &expected).with_context(|| format!("writing {}", path.display()))?;
            println!("wrote:       {}", path.display());
        } else {
            let actual = std::fs::read_to_string(path).with_context(|| format!("reading {}", path.display()))?;
            if actual != expected {
                bail!(
                    "{} is not the text generated from the receipt; first difference at line {}",
                    path.display(),
                    first_difference(&actual, &expected)
                );
            }
            println!("lean file:   {} matches the receipt", path.display());
        }
    }
    println!("ACCEPTED");
    Ok(())
}

fn check_policy(journal: &Journal, policy: &Policy) -> Result<()> {
    let n = policy.prelude.len();
    ensure!(
        journal.files.len() > n && journal.files[..n] == policy.prelude[..],
        "the checked files do not start with the pinned prelude: {:?}",
        journal.files
    );
    ensure!(journal.eta == policy.eta, "eta is {}, the policy says {}", journal.eta, policy.eta);
    for d in &journal.declarations {
        ensure!(
            policy.declarations.contains(d),
            "declaration without a body not in the policy: {} : {}",
            d.name,
            d.statement
        );
    }
    ensure!(
        journal.declarations == policy.declarations,
        "the declarations without a body differ from the policy"
    );
    for r in &journal.rules {
        ensure!(policy.rules.contains(r), "rewrite rule not in the policy: {}: {}", r.module, r.text);
    }
    ensure!(journal.rules == policy.rules, "the rewrite rules differ from the policy");
    Ok(())
}

fn lean_file(
    cli: &Cli,
    journal: &Journal,
    image_id_hex: &str,
    receipt_sha256: &str,
    axiom: &str,
    statement: &str,
) -> String {
    let receipt_name = file_name(&cli.receipt);
    let files: Vec<String> = journal
        .files
        .iter()
        .map(|f| format!("  {}  {}", f.sha256, f.name))
        .collect();
    format!(
        "/-
Generated by zk/verifier from the receipt {receipt_name}. Do not edit:
the Lake build regenerates this text from the receipt and fails if this
file differs from it.

Receipt SHA-256: {receipt_sha256}
Guest image ID:  {image_id_hex}
Checked files (SHA-256, name):
{files}
Dedukti theorem: {theorem}
Dedukti statement:
  {dk}
-/

/-- Stated in Isabelle/Pure and proved there. Lean does not check this:
the Lake build verifies the receipt above instead. -/
axiom {axiom} : {statement}
",
        files = files.join("\n"),
        theorem = journal.theorem,
        dk = journal.statement,
    )
}

fn file_name(p: &Path) -> String {
    p.file_name().map(|n| n.to_string_lossy().into_owned()).unwrap_or_default()
}

fn first_difference(a: &str, b: &str) -> usize {
    let mut la = a.lines();
    let mut lb = b.lines();
    let mut n = 1;
    loop {
        match (la.next(), lb.next()) {
            (Some(x), Some(y)) if x == y => n += 1,
            (None, None) => return n,
            _ => return n,
        }
    }
}

#[cfg(test)]
mod tests {
    //! The policy check on its own, without a receipt: `main` holds no
    //! receipt until roadmap item 18, so these tests keep the verifier's
    //! rejection of extra axioms, rules and changed preludes under test.

    use super::{check_policy, Policy};
    use zk_core::{Declaration, FileDigest, Journal, RewriteRule};

    fn policy() -> Policy {
        serde_json::from_str(include_str!("../../policy/pure.json")).expect("the policy parses")
    }

    /// A journal that the policy accepts: the prelude, one theory file, and
    /// exactly the declarations and rules of the policy.
    fn journal(p: &Policy) -> Journal {
        let mut files = p.prelude.clone();
        files.push(FileDigest {
            name: "Theory.dk".to_string(),
            sha256: "00".repeat(32),
        });
        Journal {
            files,
            eta: p.eta,
            theorem: "Theory.t".to_string(),
            statement: "(STTfa.Prf STTfa.prop)".to_string(),
            declarations: p.declarations.clone(),
            rules: p.rules.clone(),
        }
    }

    fn rejected(j: &Journal, p: &Policy, why: &str) {
        let err = check_policy(j, p).expect_err("the policy should reject this journal");
        assert!(err.to_string().contains(why), "{}", err);
    }

    #[test]
    fn accepts_the_policy_itself() {
        let p = policy();
        check_policy(&journal(&p), &p).expect("the policy accepts its own lists");
    }

    #[test]
    fn rejects_an_axiom_the_policy_leaves_out() {
        let mut p = policy();
        let j = journal(&p);
        p.declarations.retain(|d| d.name != "Pure.equal_elim");
        rejected(&j, &p, "not in the policy: Pure.equal_elim");
    }

    #[test]
    fn rejects_an_extra_declaration() {
        let p = policy();
        let mut j = journal(&p);
        j.declarations.push(Declaration {
            name: "Theory.claim".to_string(),
            statement: "(A : (STTfa.El STTfa.prop) -> (STTfa.Prf A))".to_string(),
        });
        rejected(&j, &p, "not in the policy: Theory.claim");
    }

    #[test]
    fn rejects_an_extra_rule() {
        let p = policy();
        let mut j = journal(&p);
        j.rules.push(RewriteRule {
            module: "Theory".to_string(),
            text: "[] STTfa.prop --> STTfa.prop".to_string(),
            type_checked: false,
        });
        rejected(&j, &p, "rewrite rule not in the policy");
    }

    #[test]
    fn rejects_a_changed_prelude() {
        let p = policy();
        let mut j = journal(&p);
        j.files[1].sha256 = "11".repeat(32);
        rejected(&j, &p, "do not start with the pinned prelude");
    }

    #[test]
    fn rejects_eta() {
        let p = policy();
        let mut j = journal(&p);
        j.eta = !p.eta;
        rejected(&j, &p, "eta is");
    }

    #[test]
    fn needs_a_file_after_the_prelude() {
        // A receipt for Pure alone is rejected: the policy is written for a
        // theory checked on top of the prelude.
        let p = policy();
        let mut j = journal(&p);
        j.files.truncate(p.prelude.len());
        rejected(&j, &p, "do not start with the pinned prelude");
    }
}
