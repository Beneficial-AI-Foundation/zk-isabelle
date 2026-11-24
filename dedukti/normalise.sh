#!/usr/bin/env bash
# Rewrite a .dk file written by isabelle_dedukti so that kocheck accepts it,
# and print the result on standard output.
#
# Usage: normalise.sh FILE.dk
#
# Two changes, the same as remove-requires.sh in the isabelle_dedukti
# repository:
#
# 1. Delete "#REQUIRE M." lines. kocheck does not parse this command; the
#    dependency order is given instead by the order of the files on the
#    kocheck command line.
# 2. Delete the module's own prefix where it starts a name, so that "Pure.eq"
#    becomes "eq" inside Pure.dk. kocheck wraps each file in a module named
#    after the file, and a module cannot refer to its own symbols by their
#    qualified name while it is being checked.
#
# Unlike remove-requires.sh, the prefix is only deleted at the start of a
# name, not inside a longer one. Bound variables in the export all end in
# "__var", so a shortened name cannot be captured by a bound variable.

set -euo pipefail

file="$1"
module="$(basename "$file" .dk)"

out="$(sed -e '/^#REQUIRE /d' \
  -e "s/\(^\|[^A-Za-z0-9_!?'.]\)$module\./\1/g" "$file")"

if grep -q "^#REQUIRE" <<<"$out"; then
  echo "normalise.sh: $file still contains #REQUIRE" >&2
  exit 1
fi
if grep -q "\(^\|[^A-Za-z0-9_!?'.]\)$module\." <<<"$out"; then
  echo "normalise.sh: $file still refers to its own module $module" >&2
  exit 1
fi

printf '%s\n' "$out"
