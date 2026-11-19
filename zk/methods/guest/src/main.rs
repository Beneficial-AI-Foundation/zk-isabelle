//! RISC Zero guest: check Dedukti files with Kontroli and commit the result.
//!
//! The files are private input. The journal (public output) holds the hash
//! of every file, the target theorem and its statement, every declaration
//! without a body and every rewrite rule. If any file fails to parse or
//! type-check, or the theorem is missing, the guest panics and no receipt
//! can be produced.

use risc0_zkvm::guest::env;
use risc0_zkvm::sha::{Impl, Sha256};
use zk_core::GuestInput;

fn main() {
    let input: GuestInput = env::read();
    let sha256 = |bytes: &[u8]| -> [u8; 32] {
        Impl::hash_bytes(bytes)
            .as_bytes()
            .try_into()
            .expect("a SHA-256 digest has 32 bytes")
    };
    match zk_checker::check(&input, sha256) {
        Ok(journal) => env::commit(&journal),
        Err(message) => panic!("check failed: {}", message),
    }
}
