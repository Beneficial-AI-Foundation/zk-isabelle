//! Run the checker natively on the fixtures in `examples/`.

use sha2::{Digest, Sha256};
use zk_core::{GuestInput, InputFile, Journal};

const THEOREM: &str = "Pure.protectD";

fn fixture(path: &str) -> InputFile {
    let full = format!("{}/../../examples/{}", env!("CARGO_MANIFEST_DIR"), path);
    let content = std::fs::read_to_string(&full).unwrap_or_else(|e| panic!("{}: {}", full, e));
    let name = path.rsplit('/').next().unwrap().to_string();
    InputFile { name, content }
}

fn run(files: Vec<InputFile>, theorem: &str) -> Result<Journal, String> {
    let input = GuestInput {
        files,
        theorem: theorem.to_string(),
        eta: false,
    };
    zk_checker::check(&input, |b| Sha256::digest(b).into())
}

fn pure() -> Vec<InputFile> {
    vec![fixture("pure/STTfa.dk"), fixture("pure/Pure.dk")]
}

#[test]
fn pure_checks() {
    let journal = run(pure(), THEOREM).expect("Pure should check");
    println!("{}", serde_json_like(&journal));

    assert_eq!(
        journal.statement,
        "(A__var : (STTfa.El STTfa.prop) -> \
         (STTfa.Prf (STTfa.imp (Pure.prop_const A__var) A__var)))"
    );
    let names: Vec<_> = journal.files.iter().map(|f| f.name.as_str()).collect();
    assert_eq!(names, ["STTfa.dk", "Pure.dk"]);
    // 7 declarations in STTfa (including the definitions El and Prf, which
    // have no body and get their meaning from the rewrite rules) and 23 in
    // Pure (15 constants and 8 axioms).
    assert_eq!(journal.declarations.len(), 30);
    // The three rules of STTfa, none of them type-checked.
    assert_eq!(journal.rules.len(), 3);
    assert!(journal.rules.iter().all(|r| r.module == "STTfa" && !r.type_checked));
}

#[test]
fn broken_pure_fails() {
    // pure/broken/Pure.dk replaces the proof of protectD with a proof of a
    // different statement (written by export-pure.sh).
    let files = vec![fixture("pure/STTfa.dk"), fixture("pure/broken/Pure.dk")];
    let err = run(files, THEOREM).expect_err("the broken copy of Pure should fail");
    assert!(err.contains("Unconvertible"), "{}", err);
}

#[test]
fn missing_theorem_fails() {
    let err = run(pure(), "Pure.no_such_theorem").expect_err("the theorem is not in Pure");
    assert!(err.contains("not found"), "{}", err);
}

#[test]
fn declared_theorem_is_listed() {
    // A file that simply declares the statement checks, but the declaration
    // shows up in the journal, and the theorem is not found as a theorem.
    let mut files = pure();
    files.push(InputFile {
        name: "Cheat.dk".to_string(),
        content: "claim : A : STTfa.El STTfa.prop -> STTfa.Prf A.\n".to_string(),
    });
    let err = run(files.clone(), "Cheat.claim").expect_err("a declaration is not a theorem");
    assert!(err.contains("not found"), "{}", err);

    files.push(InputFile {
        name: "Use.dk".to_string(),
        content: "thm t (A : STTfa.El STTfa.prop) : STTfa.Prf A := Cheat.claim A.\n".to_string(),
    });
    let journal = run(files, "Use.t").expect("a theorem resting on a declaration checks");
    assert!(journal.declarations.iter().any(|d| d.name == "Cheat.claim"));
}

#[test]
fn file_names_must_be_plain() {
    let mut files = pure();
    files.push(InputFile {
        name: "sub/Other.dk".to_string(),
        content: String::new(),
    });
    let err = run(files, THEOREM).expect_err("a path is not a plain module name");
    assert!(err.contains("plain identifier"), "{}", err);
}

fn serde_json_like(j: &Journal) -> String {
    format!("{:#?}", j)
}
