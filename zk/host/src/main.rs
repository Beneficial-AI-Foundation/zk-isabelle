//! Host: read Dedukti files and feed them to the Kontroli guest.
//!
//! Subcommands:
//! - `native`: run the same checker natively (no zkVM), as a reference.
//! - `execute`: run the guest in the zkVM executor and report its cycle count.
//! - `prove`: run the guest with real proving and write a succinct receipt.
//! - `image-id`: print the image ID of the guest.
//!
//! `execute` and `prove` also run the native checker and fail if the
//! journal differs from the native result.

use std::path::{Path, PathBuf};
use std::time::Instant;

use anyhow::{bail, Context, Result};
use clap::{Args, Parser, Subcommand};
use methods::{KONTROLI_GUEST_ELF, KONTROLI_GUEST_ID};
use risc0_zkvm::sha::Digest;
use risc0_zkvm::{default_executor, default_prover, ExecutorEnv, ProverOpts};
use serde::Serialize;
use sha2::{Digest as _, Sha256};
use zk_core::{GuestInput, InputFile, Journal};

#[derive(Parser)]
#[command(about = "Check Dedukti files with Kontroli inside RISC Zero")]
struct Cli {
    #[command(subcommand)]
    command: Command,
}

#[derive(Subcommand)]
enum Command {
    /// Run the checker natively, without the zkVM
    Native(InputArgs),
    /// Run the guest in the zkVM executor (no proof) and report cycles
    Execute(ExecuteArgs),
    /// Run the guest with real proving and write a succinct receipt
    Prove(ProveArgs),
    /// Print the guest image ID in hexadecimal
    ImageId,
}

#[derive(Args)]
struct InputArgs {
    /// Qualified name of the target theorem, for example ZK_Demo_Demo.imp_distrib
    #[arg(long)]
    theorem: String,
    /// Check conversion modulo eta
    #[arg(long)]
    eta: bool,
    /// Dedukti files in dependency order; each module is named after its file
    #[arg(required = true)]
    files: Vec<PathBuf>,
}

#[derive(Args)]
struct ExecuteArgs {
    #[command(flatten)]
    input: InputArgs,
    /// Write the journal as JSON to this file
    #[arg(long)]
    journal: Option<PathBuf>,
}

#[derive(Args)]
struct ProveArgs {
    #[command(flatten)]
    input: InputArgs,
    /// Write the receipt (bincode) to this file
    #[arg(long)]
    receipt: PathBuf,
    /// Write the journal as JSON to this file
    #[arg(long)]
    journal: Option<PathBuf>,
    /// Write proving statistics as JSON to this file
    #[arg(long)]
    stats: Option<PathBuf>,
}

fn main() -> Result<()> {
    match Cli::parse().command {
        Command::Native(args) => {
            let journal = native(&read_input(&args)?)?;
            println!("{}", serde_json::to_string_pretty(&journal)?);
        }
        Command::Execute(args) => execute(args)?,
        Command::Prove(args) => prove(args)?,
        Command::ImageId => println!("{}", image_id_hex()),
    }
    Ok(())
}

fn image_id_hex() -> String {
    hex::encode(Digest::from(KONTROLI_GUEST_ID).as_bytes())
}

fn read_input(args: &InputArgs) -> Result<GuestInput> {
    let mut files = Vec::new();
    for path in &args.files {
        let name = path
            .file_name()
            .and_then(|n| n.to_str())
            .with_context(|| format!("bad file name {}", path.display()))?
            .to_string();
        let content = std::fs::read_to_string(path).with_context(|| format!("reading {}", path.display()))?;
        files.push(InputFile { name, content });
    }
    Ok(GuestInput {
        files,
        theorem: args.theorem.clone(),
        eta: args.eta,
    })
}

fn native(input: &GuestInput) -> Result<Journal> {
    let sha256 = |bytes: &[u8]| -> [u8; 32] { Sha256::digest(bytes).into() };
    zk_checker::check(input, sha256).map_err(|e| anyhow::anyhow!("native check failed: {}", e))
}

fn env(input: &GuestInput) -> Result<ExecutorEnv<'static>> {
    ExecutorEnv::builder().write(input)?.build()
}

fn same_as_native(journal: &Journal, input: &GuestInput) -> Result<()> {
    if *journal != native(input)? {
        bail!("the zkVM journal differs from the native result");
    }
    Ok(())
}

fn write_json(path: &Path, value: &impl Serialize) -> Result<()> {
    let mut text = serde_json::to_string_pretty(value)?;
    text.push('\n');
    std::fs::write(path, text).with_context(|| format!("writing {}", path.display()))
}

fn execute(args: ExecuteArgs) -> Result<()> {
    let input = read_input(&args.input)?;
    let start = Instant::now();
    let session = default_executor().execute(env(&input)?, KONTROLI_GUEST_ELF)?;
    let seconds = start.elapsed().as_secs_f64();
    let journal: Journal = session.journal.decode()?;
    same_as_native(&journal, &input)?;

    println!("image ID:     {}", image_id_hex());
    println!("user cycles:  {}", session.cycles());
    println!(
        "segments:     {} (po2: {:?})",
        session.segments.len(),
        session.segments.iter().map(|s| s.po2).collect::<Vec<_>>()
    );
    println!("execute time: {:.2} s", seconds);
    println!("theorem:      {}", journal.theorem);
    println!("statement:    {}", journal.statement);
    if let Some(path) = &args.journal {
        write_json(path, &journal)?;
    }
    Ok(())
}

#[derive(Serialize)]
struct Stats {
    image_id: String,
    receipt_kind: &'static str,
    segments: usize,
    total_cycles: u64,
    user_cycles: u64,
    paging_cycles: u64,
    reserved_cycles: u64,
    proving_seconds: f64,
    receipt_bytes: usize,
    journal_bytes: usize,
}

fn prove(args: ProveArgs) -> Result<()> {
    // Always prove for real, even if RISC0_DEV_MODE is set.
    let opts = ProverOpts::succinct().with_dev_mode(false);
    let input = read_input(&args.input)?;
    let start = Instant::now();
    let info = default_prover().prove_with_opts(env(&input)?, KONTROLI_GUEST_ELF, &opts)?;
    let seconds = start.elapsed().as_secs_f64();

    info.receipt
        .verify(KONTROLI_GUEST_ID)
        .context("the new receipt does not verify")?;
    let journal: Journal = info.receipt.journal.decode()?;
    same_as_native(&journal, &input)?;

    let bytes = bincode::serialize(&info.receipt)?;
    std::fs::write(&args.receipt, &bytes).with_context(|| format!("writing {}", args.receipt.display()))?;
    let stats = Stats {
        image_id: image_id_hex(),
        receipt_kind: "succinct",
        segments: info.stats.segments,
        total_cycles: info.stats.total_cycles,
        user_cycles: info.stats.user_cycles,
        paging_cycles: info.stats.paging_cycles,
        reserved_cycles: info.stats.reserved_cycles,
        proving_seconds: (seconds * 10.0).round() / 10.0,
        receipt_bytes: bytes.len(),
        journal_bytes: info.receipt.journal.bytes.len(),
    };
    println!("{}", serde_json::to_string_pretty(&stats)?);
    if let Some(path) = &args.journal {
        write_json(path, &journal)?;
    }
    if let Some(path) = &args.stats {
        write_json(path, &stats)?;
    }
    Ok(())
}
