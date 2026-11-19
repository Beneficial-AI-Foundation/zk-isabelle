#!/usr/bin/env bash
# Milestone 6 check: lake build succeeds with the committed receipt and
# fails when the axiom changes by one character or the receipt is
# replaced. Every file it changes is restored on exit.

set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
receipts="$(dirname "$here")/zk/receipts"
axiom_file="$here/ZkIsabelle/Imported.lean"
receipt="$receipts/imp_distrib.receipt"
other="$receipts/other/proof_208.receipt"

cd "$here"
tmp="$(mktemp -d)"
cp "$axiom_file" "$tmp/Imported.lean"
cp "$receipt" "$tmp/imp_distrib.receipt"
restore() {
  cp "$tmp/Imported.lean" "$axiom_file"
  cp "$tmp/imp_distrib.receipt" "$receipt"
  rm -rf "$tmp"
}
trap restore EXIT

lake build
echo "OK: lake build succeeds with the committed receipt"

# expect_build_failure DESCRIPTION EXPECTED_MESSAGE
expect_build_failure() {
  local what="$1" expected="$2"
  if lake build > "$tmp/build.log" 2>&1; then
    echo "FAIL: lake build succeeds with $what" >&2
    exit 1
  fi
  if ! grep -qF "$expected" "$tmp/build.log"; then
    echo "FAIL: lake build fails with $what for an unexpected reason:" >&2
    cat "$tmp/build.log" >&2
    exit 1
  fi
  echo "OK: lake build fails with $what: $(grep -m1 REJECTED "$tmp/build.log")"
}

# One character of the axiom: the last A becomes B. The result is still a
# well-formed (and false) Lean statement.
sed -i 's/→ (A → B) → A → C$/→ (A → B) → B → C/' "$axiom_file"
grep -q '→ (A → B) → B → C$' "$axiom_file"
expect_build_failure "one character of the axiom changed" "is not the text generated from the receipt"
cp "$tmp/Imported.lean" "$axiom_file"

# The receipt replaced by a corrupted copy: one byte of the seal changed.
cp "$tmp/imp_distrib.receipt" "$receipt"
size=$(stat -c %s "$receipt")
offset=$((size / 2))
byte=$(od -An -tu1 -j "$offset" -N1 "$receipt" | tr -d ' ')
printf "$(printf '\\%03o' $(((byte + 1) % 256)))" |
  dd of="$receipt" bs=1 seek="$offset" conv=notrunc status=none
expect_build_failure "a corrupted receipt" "verification indicates proof is invalid"

# The receipt replaced by a truncated copy.
head -c 1000 "$tmp/imp_distrib.receipt" > "$receipt"
expect_build_failure "a truncated receipt" "the receipt file is not a receipt"

# The receipt replaced by another valid receipt, for a different theorem of
# the same files.
if [[ -f "$other" ]]; then
  cp "$other" "$receipt"
  expect_build_failure "a valid receipt for another theorem" "is about ZK_Demo_Demo.proof_208"
else
  echo "SKIP: $other is missing"
fi

cp "$tmp/imp_distrib.receipt" "$receipt"
lake build
echo "OK: lake build succeeds again after restoring"
echo "OK: milestone 6 check passed"
