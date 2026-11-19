#!/usr/bin/env bash
# Milestone 4: prove the demo for real and write the receipt, the journal,
# the proving statistics and the guest image ID to zk/receipts/.
#
# Proving runs on the CPU and takes several minutes. Afterwards, run
# zk/verify.sh to check the receipt.

set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
examples="$(dirname "$here")/examples"
out="$here/receipts"

cd "$here"
cargo build --release -p host
mkdir -p "$out"

target/release/host image-id > "$out/image-id.txt"
target/release/host prove --theorem ZK_Demo_Demo.imp_distrib \
  --receipt "$out/imp_distrib.receipt" \
  --journal "$out/imp_distrib.journal.json" \
  --stats "$out/imp_distrib.stats.json" \
  "$examples/pure/STTfa.dk" "$examples/pure/Pure.dk" "$examples/demo/ZK_Demo_Demo.dk"
echo "OK: wrote $(ls "$out" | tr '\n' ' ')"
