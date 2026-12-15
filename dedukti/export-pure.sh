#!/usr/bin/env bash
# Export Pure to Dedukti with isabelle_dedukti, normalise the files for
# kocheck, write them to dedukti/pure/, and check them with kocheck. Then
# write the negative fixture dedukti/pure/broken/Pure.dk, a copy with one
# proof broken, and confirm that kocheck rejects it.
#
# Requires Isabelle2025-2 with the isabelle_dedukti component registered,
# and kocheck on the PATH (see CLAUDE.md). Isabelle2025 gives the same files.

set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
out="$here/pure"
isadk="$(isabelle getenv -b ISABELLE_DEDUKTI_HOME)"
if [[ -z "$isadk" ]]; then
  echo "FAIL: the isabelle_dedukti component is not registered" >&2
  exit 1
fi

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

# Export. STTfa.dk is the prelude that encodes Isabelle's logic; the exporter
# expects it in the output directory and ships it in its repository.
cp "$isadk/STTfa.dk" "$tmp/"
isabelle dedukti_generate -k -D "$tmp" Pure

# The generated dkcheck_Pure.mk gives the order STTfa, Pure, session_Pure.
# session_Pure.dk holds only "#REQUIRE Pure." and is empty after
# normalisation, so it is left out.
files=(STTfa.dk Pure.dk)

mkdir -p "$out"
for f in "${files[@]}"; do
  "$here/normalise.sh" "$tmp/$f" > "$out/$f"
done

# Check natively. kocheck warns about the three rewrite rules in STTfa.dk
# because their pattern variables carry no type annotations, so it cannot
# check that those rules preserve types. The prelude is trusted (see
# docs/archive/PLAN.md, trust item 1).
(cd "$out" && kocheck "${files[@]}")
echo "OK: kocheck accepts dedukti/pure/{$(IFS=,; echo "${files[*]}")}"

# Negative fixture: replace the proof of protectD with a proof of a
# different statement and write the result to dedukti/pure/broken/Pure.dk,
# which the checker tests and zk/execute.sh use. kocheck must reject it.
# kocheck derives module names from file names, so the check runs on copies
# that sit side by side in a temporary directory.
good_proof=':= equal_elim (prop_const A__var) A__var (prop_def A__var).'
bad_proof=':= reflexive STTfa.prop A__var.'
grep -qF "thm protectD (A__var : STTfa.El STTfa.prop) : STTfa.Prf (STTfa.imp (prop_const A__var) A__var) $good_proof" "$out/Pure.dk"
mkdir -p "$out/broken"
sed "/^thm protectD /s/$good_proof/$bad_proof/" "$out/Pure.dk" > "$out/broken/Pure.dk"
if cmp -s "$out/Pure.dk" "$out/broken/Pure.dk"; then
  echo "FAIL: could not break the proof of protectD" >&2
  exit 1
fi
mkdir "$tmp/broken"
cp "$out/STTfa.dk" "$out/broken/Pure.dk" "$tmp/broken/"
if (cd "$tmp/broken" && kocheck "${files[@]}") 2> "$tmp/broken.log"; then
  echo "FAIL: kocheck accepts Pure.dk with a broken proof of protectD" >&2
  exit 1
fi
grep -q 'Unconvertible' "$tmp/broken.log" || {
  echo "FAIL: kocheck rejects the broken copy for an unexpected reason:" >&2
  cat "$tmp/broken.log" >&2
  exit 1
}
echo "OK: kocheck rejects dedukti/pure/broken/Pure.dk (protectD proves another statement)"

(cd "$out" && wc -c "${files[@]}" broken/Pure.dk && sha256sum "${files[@]}" broken/Pure.dk)
echo "OK: Pure export check passed"
