#!/usr/bin/env bash
# Milestone 2 check: build the ZK_Demo session, export it to Dedukti with
# isabelle_dedukti, normalise the theory file for kocheck, and write it to
# examples/demo/. Then check it with kocheck on top of the Pure fixtures in
# examples/pure/, confirm that the lemma imp_distrib is in the output, and
# confirm that kocheck rejects the broken fixture in examples/demo/broken/.
#
# Run examples/export-pure.sh first if examples/pure/ is missing.

set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
root="$(dirname "$here")"
out="$here/demo"
theory_file=ZK_Demo_Demo.dk
pure_files=(STTfa.dk Pure.dk)

isadk="$(isabelle getenv -b ISABELLE_DEDUKTI_HOME)"
if [[ -z "$isadk" ]]; then
  echo "FAIL: the isabelle_dedukti component is not registered" >&2
  exit 1
fi

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

# Build. The ML block in isabelle/Demo.thy fails the build if imp_distrib
# depends on an oracle or lacks a recorded proof term.
isabelle build -b -d "$root/isabelle" ZK_Demo

# Export. The generated dkcheck_ZK_Demo.mk gives the order Pure, then
# ZK_Demo_orphans, then ZK_Demo_Demo, then session_ZK_Demo. The orphans and
# session files hold only #REQUIRE lines, so they are empty after
# normalisation and are left out.
mkdir "$tmp/export"
cp "$isadk/STTfa.dk" "$tmp/export/"
isabelle dedukti_generate -k -d "$root/isabelle" -D "$tmp/export" ZK_Demo

mkdir -p "$out"
"$here/normalise.sh" "$tmp/export/$theory_file" > "$out/$theory_file"

# The exporter exits with status 0 even when it fails to translate a proof
# (for example a proof that uses sorry); it then leaves the theorem out.
# So check that the lemma is present and is a theorem with a proof body.
if ! grep -q '^thm imp_distrib .* := ' "$out/$theory_file"; then
  echo "FAIL: imp_distrib is missing from $theory_file" >&2
  exit 1
fi
echo "OK: imp_distrib is a theorem with a proof body in examples/demo/$theory_file"

# kocheck derives module names from file paths, so all files must sit in
# one directory under their plain names.
check() {
  local dir="$1" theory="$2"
  rm -rf "$dir"
  mkdir -p "$dir"
  for f in "${pure_files[@]}"; do cp "$here/pure/$f" "$dir/"; done
  cp "$theory" "$dir/$theory_file"
  (cd "$dir" && kocheck "${pure_files[@]}" "$theory_file")
}

check "$tmp/good" "$out/$theory_file"
echo "OK: kocheck accepts STTfa.dk, Pure.dk and $theory_file"

# The broken fixture changes the last argument of the proof of imp_distrib
# from H (a proof of A ⟹ B ⟹ C) to Ha (a proof of A ⟹ B).
good_tail='Hb__var Ha__var H__var).'
bad_tail='Hb__var Ha__var Ha__var).'
mkdir -p "$out/broken"
sed "/^thm imp_distrib /s/$good_tail\$/$bad_tail/" "$out/$theory_file" \
  > "$out/broken/$theory_file"
if cmp -s "$out/$theory_file" "$out/broken/$theory_file"; then
  echo "FAIL: could not break the proof of imp_distrib" >&2
  exit 1
fi
if check "$tmp/broken" "$out/broken/$theory_file" 2> "$tmp/broken.log"; then
  echo "FAIL: kocheck accepts the broken fixture" >&2
  exit 1
fi
grep -q 'Unconvertible' "$tmp/broken.log" || {
  echo "FAIL: kocheck rejects the broken fixture for an unexpected reason:" >&2
  cat "$tmp/broken.log" >&2
  exit 1
}
echo "OK: kocheck rejects examples/demo/broken/$theory_file"

(cd "$out" && wc -c "$theory_file" "broken/$theory_file" \
  && sha256sum "$theory_file" "broken/$theory_file")
echo "OK: milestone 2 check passed"
