#!/usr/bin/env bash
# Build the theory dependency graph of Isabelle/HOL and l4v (roadmap item 3).
#
#   docs/graph/build.sh L4V_CHECKOUT [--check-isabelle]
#
# L4V_CHECKOUT is a git clone of https://github.com/seL4/l4v that contains
# the commit pinned in docs/graph/config.json. The script adds a scratch
# worktree of it at the pin, generates the design spec there with l4v's own
# translator (make design in spec/design, which needs Python 3 and cpp),
# and runs theory_graph.py, which writes docs/graph/graph.json,
# docs/graph/out/theory-graph.html and the generated part of README.md.
# With --check-isabelle it then compares the graph with Isabelle's own
# listing of the session sources (check_isabelle.py). The worktree is
# removed on exit.

set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
l4v="${1:?usage: docs/graph/build.sh L4V_CHECKOUT [--check-isabelle]}"
check="${2:-}"
if [ -n "$check" ] && [ "$check" != "--check-isabelle" ]; then
  echo "usage: docs/graph/build.sh L4V_CHECKOUT [--check-isabelle]" >&2
  exit 2
fi

for tool in git make python3 cpp rsync isabelle; do
  if ! command -v "$tool" > /dev/null; then
    echo "FAIL: $tool is not on the PATH (see the prerequisites in CLAUDE.md)" >&2
    exit 1
  fi
done

# The parsers' regression cases, before anything is read.
python3 -m unittest discover -q -s "$here" -p 'test_*.py'

pin="$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["pins"]["l4v"])' "$here/config.json")"
arch="$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["arch"])' "$here/config.json")"
if ! git -C "$l4v" cat-file -e "$pin^{commit}" 2>/dev/null; then
  echo "FAIL: $l4v does not contain the pinned commit $pin (run git fetch there)" >&2
  exit 1
fi
isabelle_home="$(isabelle getenv -b ISABELLE_HOME)"
isabelle_id="$(isabelle getenv -b ISABELLE_IDENTIFIER)"

work="$(mktemp -d)"
cleanup() {
  git -C "$l4v" worktree remove --force "$work/l4v" >/dev/null 2>&1 || true
  git -C "$l4v" worktree prune
  rm -rf "$work"
}
trap cleanup EXIT

w="$work/l4v"
git -C "$l4v" worktree add --quiet --detach "$w" "$pin"
echo "l4v worktree at $(git -C "$w" rev-parse HEAD)"
echo "Generating the design spec (make design in spec/design)"
# The translator reads the Haskell model from $L4CAP when it is set, so it
# is set here to the worktree's copy, whatever the caller's environment says.
if ! L4CAP="$w/spec/haskell" make -C "$w/spec/design" design > "$work/make-design.log" 2>&1; then
  cat "$work/make-design.log" >&2
  echo "FAIL: make design" >&2
  exit 1
fi
# The worktree is new, so make design ran the translator; check that it
# wrote a non-empty theory for every skeleton of the architecture.
missing=""
for s in "$w"/spec/design/skel/*.thy "$w/spec/design/skel/$arch"/*.thy; do
  rel="${s#"$w"/spec/design/skel/}"
  [ -s "$w/spec/design/$rel" ] || missing="$missing spec/design/$rel"
done
for s in "$w/spec/design/m-skel/$arch"/*.thy; do
  out="spec/machine/$arch/$(basename "$s")"
  [ -s "$w/$out" ] || missing="$missing $out"
done
if [ -n "$missing" ]; then
  echo "FAIL: make design did not generate:$missing" >&2
  exit 1
fi

python3 "$here/theory_graph.py" --isabelle "$isabelle_home" --isabelle-id "$isabelle_id" \
  --l4v "$w"

if [ "$check" = "--check-isabelle" ]; then
  python3 "$here/check_isabelle.py" --isabelle "$isabelle_home" --l4v "$w"
fi
echo "OK: theory graph built"
