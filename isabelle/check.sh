#!/usr/bin/env bash
# Session check (the recording part of milestone 2): build the ZK_Demo session
# with proof recording and confirm that the proof term of imp_distrib was
# recorded and exported.
#
# The build itself fails if imp_distrib depends on an oracle (including sorry)
# or if any node of its derivation has no recorded proof term (see the ML
# block in Demo.thy). This script then confirms that the build database
# holds the exports that isabelle_dedukti reads: the theory facts and the
# proof terms. Finally it builds two broken copies of the session and
# confirms that both fail:
#   - the proof replaced by sorry, built with quick_and_dirty so that
#     Isabelle itself accepts the cheat;
#   - the session built with record_proofs = 0.

set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
session=ZK_Demo
theory="$session.Demo"

isabelle build -b -v -d "$here" "$session"

exports="$(isabelle export -d "$here" -l "$session")"

if ! grep -qx "$theory:theory/thms" <<<"$exports"; then
  echo "FAIL: no exported facts for $theory" >&2
  exit 1
fi

if ! grep -q "^$theory:proofs/" <<<"$exports"; then
  echo "FAIL: no exported proof terms for $theory" >&2
  exit 1
fi

echo "OK: $session built; $theory exports facts and proof terms:"
grep -E "^$theory:(theory/thms|proofs/)" <<<"$exports"

# Negative checks. Each broken copy gets its own session name so that the
# build database of ZK_Demo is left alone.
tmp="$(mktemp -d)"
store="$(isabelle getenv -b ISABELLE_HOME_USER)/heaps/$(isabelle getenv -b ML_IDENTIFIER)"
cleanup() {
  rm -rf "$tmp"
  rm -f "$store"/ZK_Demo_Sorry "$store"/ZK_Demo_NoRec \
    "$store"/log/ZK_Demo_Sorry{,.db,.gz} "$store"/log/ZK_Demo_NoRec{,.db,.gz}
}
trap cleanup EXIT

# expect_failure NAME EXPECTED_MESSAGE [BUILD_OPTIONS...]
expect_failure() {
  local name="$1" expected="$2"
  shift 2
  local log
  if log="$(isabelle build -b "$@" -d "$tmp/$name" "$name" 2>&1)"; then
    echo "FAIL: broken session $name built successfully" >&2
    exit 1
  fi
  if ! grep -qF "$expected" <<<"$log"; then
    echo "FAIL: broken session $name failed for an unexpected reason:" >&2
    echo "$log" >&2
    exit 1
  fi
  echo "OK: broken session $name fails with: $expected"
}

mkdir -p "$tmp/ZK_Demo_Sorry" "$tmp/ZK_Demo_NoRec"

sed 's/^session ZK_Demo =/session ZK_Demo_Sorry =/' "$here/ROOT" \
  > "$tmp/ZK_Demo_Sorry/ROOT"
# Replace the structured proof (from "proof -" to "qed") with sorry.
sed '/^proof -$/,/^qed$/c\sorry' "$here/Demo.thy" \
  > "$tmp/ZK_Demo_Sorry/Demo.thy"
grep -qx sorry "$tmp/ZK_Demo_Sorry/Demo.thy"

sed -e 's/^session ZK_Demo =/session ZK_Demo_NoRec =/' \
    -e 's/record_proofs = 2/record_proofs = 0/' \
  "$here/ROOT" > "$tmp/ZK_Demo_NoRec/ROOT"
grep -q 'record_proofs = 0' "$tmp/ZK_Demo_NoRec/ROOT"
cp "$here/Demo.thy" "$tmp/ZK_Demo_NoRec/"

expect_failure ZK_Demo_Sorry "imp_distrib depends on an oracle" -o quick_and_dirty
expect_failure ZK_Demo_NoRec "imp_distrib has derivation nodes without recorded proof terms"

echo "OK: session check passed"
