#!/usr/bin/env bash
# Run the Kontroli guest in the RISC Zero executor (no proof) on Pure with
# the target Pure.protectD, record its cycle count, and confirm that the
# guest fails on the broken copy of Pure.
#
# Requires the RISC Zero toolchain (rzup install) and the fixtures in
# examples/ (see examples/README.md).

set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
examples="$(dirname "$here")/examples"
theorem=Pure.protectD
sttfa="$examples/pure/STTfa.dk"

cd "$here"

# The checker on its own, natively: good, broken, missing and forged inputs.
cargo test --release -p zk-checker

cargo build --release -p host
host=target/release/host

# The host also runs the checker natively and fails if the zkVM journal
# differs from the native one.
"$host" execute --theorem "$theorem" --journal journal-execute.json \
  "$sttfa" "$examples/pure/Pure.dk" | tee execute.log
echo "OK: the guest accepts Pure in execute mode"

if "$host" execute --theorem "$theorem" \
  "$sttfa" "$examples/pure/broken/Pure.dk" 2> broken.log; then
  echo "FAIL: the guest accepts the broken copy of Pure" >&2
  exit 1
fi
if ! grep -q 'Guest panicked: check failed: Pure.dk: command 34: Typing(Unconvertible)' broken.log; then
  echo "FAIL: the guest fails on the broken copy of Pure for an unexpected reason:" >&2
  cat broken.log >&2
  exit 1
fi
echo "OK: the guest panics on the broken copy of Pure: $(grep 'Guest panicked' broken.log)"
rm -f broken.log execute.log journal-execute.json
echo "OK: execute-mode check passed"
