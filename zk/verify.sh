#!/usr/bin/env bash
# Milestone 4 check: the receipt in zk/receipts/ verifies, and the verifier
# rejects it with a wrong image ID, a corrupted receipt, a wrong theorem
# name, or a policy that does not allow one of the axioms it rests on.

set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$here"
cargo build --release -p verifier
verifier=target/release/verifier
r=receipts

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

args=(--receipt "$r/imp_distrib.receipt" --image-id "$r/image-id.txt"
      --policy policy/pure.json --theorem ZK_Demo_Demo.imp_distrib)

"$verifier" "${args[@]}"
echo "OK: the receipt verifies"

# expect_reject DESCRIPTION EXPECTED_MESSAGE VERIFIER_ARGS...
expect_reject() {
  local what="$1" expected="$2"
  shift 2
  if "$verifier" "$@" > "$tmp/out" 2>&1; then
    echo "FAIL: the verifier accepts $what" >&2
    exit 1
  fi
  if ! grep -qF "$expected" "$tmp/out"; then
    echo "FAIL: the verifier rejects $what for an unexpected reason:" >&2
    cat "$tmp/out" >&2
    exit 1
  fi
  echo "OK: rejects $what: $(grep REJECTED "$tmp/out")"
}

# A wrong image ID: flip the last hexadecimal digit.
id="$(cat "$r/image-id.txt")"
last="${id: -1}"
if [[ "$last" == 0 ]]; then flipped=1; else flipped=0; fi
echo "${id%?}$flipped" > "$tmp/wrong-id.txt"
expect_reject "a wrong image ID" "does not verify against image ID" \
  --receipt "$r/imp_distrib.receipt" --image-id "$tmp/wrong-id.txt" \
  --policy policy/pure.json --theorem ZK_Demo_Demo.imp_distrib

# A corrupted receipt: change one byte of the seal, far from the journal.
cp "$r/imp_distrib.receipt" "$tmp/corrupt.receipt"
size=$(stat -c %s "$tmp/corrupt.receipt")
offset=$((size / 2))
byte=$(od -An -tu1 -j "$offset" -N1 "$tmp/corrupt.receipt" | tr -d ' ')
printf "$(printf '\\%03o' $(((byte + 1) % 256)))" |
  dd of="$tmp/corrupt.receipt" bs=1 seek="$offset" conv=notrunc status=none
expect_reject "a corrupted receipt" "REJECTED" \
  --receipt "$tmp/corrupt.receipt" --image-id "$r/image-id.txt" \
  --policy policy/pure.json --theorem ZK_Demo_Demo.imp_distrib

# A wrong theorem name.
expect_reject "a different theorem name" "is about ZK_Demo_Demo.imp_distrib" \
  --receipt "$r/imp_distrib.receipt" --image-id "$r/image-id.txt" \
  --policy policy/pure.json --theorem ZK_Demo_Demo.imp_trans

# A policy that does not allow the axiom Pure.equal_elim.
python3 -I - policy/pure.json "$tmp/strict.json" <<'EOF'
import json, sys
policy = json.load(open(sys.argv[1]))
policy["declarations"] = [d for d in policy["declarations"] if d["name"] != "Pure.equal_elim"]
json.dump(policy, open(sys.argv[2], "w"))
EOF
expect_reject "a policy without Pure.equal_elim" "not in the policy: Pure.equal_elim" \
  --receipt "$r/imp_distrib.receipt" --image-id "$r/image-id.txt" \
  --policy "$tmp/strict.json" --theorem ZK_Demo_Demo.imp_distrib

echo "OK: milestone 4 check passed"
