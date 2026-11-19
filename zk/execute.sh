#!/usr/bin/env bash
# Milestone 3 check: run the Kontroli guest in the RISC Zero executor (no
# proof) on Pure plus the demo, record its cycle count, and confirm that the
# guest fails on the broken fixture.
#
# Requires the RISC Zero toolchain (rzup install) and the fixtures in
# examples/ (see examples/README.md).

set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
examples="$(dirname "$here")/examples"
theorem=ZK_Demo_Demo.imp_distrib
pure=("$examples/pure/STTfa.dk" "$examples/pure/Pure.dk")

cd "$here"

# The checker on its own, natively: good, broken, missing and forged inputs.
cargo test --release -p zk-checker

cargo build --release -p host
host=target/release/host

# The host also runs the checker natively and fails if the zkVM journal
# differs from the native one.
"$host" execute --theorem "$theorem" --journal journal-execute.json \
  "${pure[@]}" "$examples/demo/ZK_Demo_Demo.dk" | tee execute.log
echo "OK: the guest accepts Pure plus the demo in execute mode"

if "$host" execute --theorem "$theorem" \
  "${pure[@]}" "$examples/demo/broken/ZK_Demo_Demo.dk" 2> broken.log; then
  echo "FAIL: the guest accepts the broken fixture" >&2
  exit 1
fi
if ! grep -q 'Guest panicked: check failed: ZK_Demo_Demo.dk: command 3: Typing(Unconvertible)' broken.log; then
  echo "FAIL: the guest fails on the broken fixture for an unexpected reason:" >&2
  cat broken.log >&2
  exit 1
fi
echo "OK: the guest panics on the broken fixture: $(grep 'Guest panicked' broken.log)"
rm -f broken.log execute.log journal-execute.json
echo "OK: milestone 3 check passed"
