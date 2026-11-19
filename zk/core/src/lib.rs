//! Types shared by the guest, the host and the verifier.
//!
//! The guest reads a [`GuestInput`] (private) and commits a [`Journal`]
//! (public). The journal says: these files, with these hashes, type-check in
//! Kontroli, in this order; they contain this theorem with this statement;
//! and these are all the declarations without a body and all the rewrite
//! rules they contain, which are the only things the theorem may rest on
//! besides checked proofs.

use serde::{Deserialize, Serialize};

/// Private input of the guest.
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct GuestInput {
    /// Dedukti files, in dependency order.
    pub files: Vec<InputFile>,
    /// Qualified name of the target theorem, for example
    /// `ZK_Demo_Demo.imp_distrib`.
    pub theorem: String,
    /// Whether conversion is checked modulo eta.
    pub eta: bool,
}

/// One Dedukti file. Its module name is the file name without `.dk`.
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct InputFile {
    pub name: String,
    pub content: String,
}

/// Public output of the guest.
#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub struct Journal {
    /// Every checked file, in the order checked.
    pub files: Vec<FileDigest>,
    /// Whether conversion was checked modulo eta.
    pub eta: bool,
    /// Qualified name of the target theorem.
    pub theorem: String,
    /// Canonical statement (type) of the target theorem.
    pub statement: String,
    /// Every constant introduced without a body, in the order introduced.
    /// Those whose type is a proof (`STTfa.Prf ...`) act as axioms.
    pub declarations: Vec<Declaration>,
    /// Every rewrite rule, in the order added.
    pub rules: Vec<RewriteRule>,
}

/// A file name and the SHA-256 hash of its content, in hexadecimal.
#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub struct FileDigest {
    pub name: String,
    pub sha256: String,
}

/// A constant introduced without a body.
#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub struct Declaration {
    /// Qualified name.
    pub name: String,
    /// Canonical type.
    pub statement: String,
}

/// A rewrite rule.
#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub struct RewriteRule {
    /// Module (file) that adds the rule.
    pub module: String,
    /// Canonical text of the rule.
    pub text: String,
    /// Whether Kontroli checked that the rule preserves types. Kontroli
    /// checks this only when every pattern variable has a type annotation;
    /// it adds the rule either way.
    pub type_checked: bool,
}
