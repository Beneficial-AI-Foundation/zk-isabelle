#!/usr/bin/env bash
# Regenerate the walkthrough page (published as a claude.ai Artifact; see
# README.md) from the repository and fresh tool outputs.
#
# Usage: docs/walkthrough/build.sh [OUT_HTML]
#   OUT_HTML defaults to docs/walkthrough/out/zk-isabelle-walkthrough.html
#
# Needs the full toolchain (CLAUDE.md), a built zk workspace
# (zk/execute.sh) and the receipt in zk/receipts/. The page links to the
# current commit on GitHub, so commit and push before building.

set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
root="$(cd "$here/../.." && pwd)"
out="${1:-$here/out/zk-isabelle-walkthrough.html}"

if ! git -C "$root" diff --quiet HEAD; then
  echo "FAIL: the working tree has uncommitted changes; the page links to HEAD" >&2
  exit 1
fi

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
data="$tmp/data"
raw="$tmp/raw"
mkdir -p "$data" "$raw" "$(dirname "$out")"

git -C "$root" rev-parse HEAD > "$data/commit.txt"

# Isabelle: what the ML check printed.
isabelle build -b -d "$root/isabelle" ZK_Demo > /dev/null
isabelle build_log -T ZK_Demo.Demo ZK_Demo > "$data/build_log.txt"

# Dedukti: the raw exporter output for Pure, before normalisation.
cp "$(isabelle getenv -b ISABELLE_DEDUKTI_HOME)/STTfa.dk" "$raw/"
isabelle dedukti_generate -k -D "$raw" Pure > /dev/null

# kocheck on the good and the broken fixture.
for case in good broken; do
  dir="$tmp/kocheck-$case"
  mkdir -p "$dir"
  cp "$root/examples/pure/STTfa.dk" "$root/examples/pure/Pure.dk" "$dir/"
  if [[ "$case" == good ]]; then
    cp "$root/examples/demo/ZK_Demo_Demo.dk" "$dir/"
    log="$data/kocheck.txt"
  else
    cp "$root/examples/demo/broken/ZK_Demo_Demo.dk" "$dir/"
    log="$data/kocheck-broken.txt"
  fi
  status=0
  (cd "$dir" && kocheck STTfa.dk Pure.dk ZK_Demo_Demo.dk) > "$log" 2>&1 || status=$?
  echo "exit=$status" >> "$log"
done

# The guest in execute mode, on the good and the broken fixture.
host="$root/zk/target/release/host"
pure=("$root/examples/pure/STTfa.dk" "$root/examples/pure/Pure.dk")
"$host" execute --theorem ZK_Demo_Demo.imp_distrib \
  "${pure[@]}" "$root/examples/demo/ZK_Demo_Demo.dk" > "$data/execute.txt" 2>&1
"$host" execute --theorem ZK_Demo_Demo.imp_distrib \
  "${pure[@]}" "$root/examples/demo/broken/ZK_Demo_Demo.dk" > "$data/execute-broken.txt" 2>&1 || true

# The verifier and the Lean binding, with their tamper tests.
"$root/zk/verify.sh" > "$data/verify.txt" 2>&1
"$root/lean/check-binding.sh" > "$data/binding.txt" 2>&1

python3 -I "$here/build_page.py" "$root" "$data" "$raw" "$out"
