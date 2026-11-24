#!/usr/bin/env python3
"""Compare the theory graph with Isabelle's own view of the same sessions.

    check_isabelle.py --isabelle ISABELLE_HOME --l4v L4V_DIR [--config FILE] [--json FILE]

L4V_DIR is the scratch worktree that build.sh prepared (the design spec
generated). The script writes the stubs of config.json into it, so that
Isabelle finds every file it expects (the C-build theories are stubbed with
the imports the config gives them). With L4V_ARCH set, over the stage
sessions and every available S6 candidate, it then asks Isabelle two
things, neither of which builds anything:

- `isabelle build -n -l` lists, for each session, the theory files its
  build would load;
- isabelle_imports.scala runs Sessions.deps, the dependency computation
  `isabelle build` starts with, and prints every theory Isabelle loads with
  its file and its direct imports.

and checks:

  (a) every theory of the graph is listed by Isabelle, under its own
      session or under a session that requires its session (a session also
      loads the theories of the sessions it names under `sessions`);
  (b) every l4v theory Isabelle lists is in the graph, unless its session
      is neither a stage session nor a loaded S6 candidate: the graph
      reaches such sessions only through imports, so their other theories
      are left out. Those are printed with their count;
  (c) every theory of the graph has the name Isabelle gives it and exactly
      the direct imports Isabelle resolves for it (compared by file; Pure is
      left out of the graph and of the comparison).

For the sessions of the Isabelle distribution, (b) does not apply, since
the graph holds only the theories that something imports.
Python 3, standard library only.
"""

import argparse
import json
import os
import re
import subprocess
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from theory_graph import Graph, GraphError  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--isabelle", required=True)
    ap.add_argument("--l4v", required=True)
    ap.add_argument("--config", default=os.path.join(HERE, "config.json"))
    ap.add_argument("--json", default=os.path.join(HERE, "graph.json"))
    a = ap.parse_args()
    with open(a.config, encoding="utf-8") as f:
        cfg = json.load(f)
    with open(a.json, encoding="utf-8") as f:
        g = json.load(f)

    gr = Graph(a.isabelle, a.l4v, cfg)
    gr.read_roots(gr.isa)
    gr.read_roots(gr.l4v)

    # Stubs, so that Isabelle can list every session.
    ic = cfg["isabelle_check"]
    for d in ic["directories"]:
        os.makedirs(gr.l4v_path(d), exist_ok=True)
    for p in ic["files"]:
        path = gr.l4v_path(p)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, "a").close()
    for t in cfg["c_build"]["theories"]:
        path = gr.l4v_path(t["path"]) + ".thy"
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(f"theory {os.path.basename(path)[:-4]} imports "
                    + " ".join(f'"{i}"' for i in t["imports"]) + " begin end\n")

    stage_sessions = ["HOL"] + [n for st in cfg["stages"].values() for n in st.get("sessions", [])]
    loaded = [n for n, c in g["s6"]["candidates"].items() if c["status"] == "available"]
    selected = sorted(set(stage_sessions) | set(loaded))
    env = dict(os.environ, L4V_ARCH=cfg["arch"])
    run = subprocess.run(["isabelle", "build", "-n", "-l", "-d", a.l4v] + selected,
                         capture_output=True, text=True, env=env)
    out = run.stdout + run.stderr
    errors = [line for line in out.splitlines() if line.startswith("***")]
    # `isabelle build -n` exits 1 when the sessions are not built, even with no error.
    if run.returncode not in (0, 1) or errors:
        print("FAIL: isabelle build -n -l reports errors:", file=sys.stderr)
        print("\n".join(errors[:20]) or out[-2000:], file=sys.stderr)
        return 1

    # The listing is a "Session CHAPTER/NAME (GROUPS)" line per session,
    # followed by its source files, one per line, indented.
    listers = defaultdict(set)
    listed_sessions = set()
    cur = None
    for line in out.splitlines():
        m = re.match(r"Session [^/\s]+/(\S+)", line)
        if m:
            cur = m.group(1)
            listed_sessions.add(cur)
            continue
        if line.startswith("  ") and line.strip().endswith(".thy"):
            if cur is None:
                print(f"FAIL: a theory file before any session in the listing: {line.strip()}", file=sys.stderr)
                return 1
            listers[os.path.realpath(line.strip())].add(cur)
    unknown = sorted(listed_sessions - set(gr.sessions))
    absent = sorted(set(selected) - listed_sessions)
    if unknown or absent or not listers:
        print(f"FAIL: unexpected listing: unknown sessions {unknown}, selected sessions not listed "
              f"{absent}, {len(listers)} theory files", file=sys.stderr)
        return 1

    def absolute(rel):
        root, path = rel.split("/", 1)
        return os.path.realpath(os.path.join(gr.isa if root == "isabelle" else gr.l4v, path))

    graph_files = {absolute(t["file"]): t for t in g["theories"]}
    by_name = {t["name"]: t for t in g["theories"]}
    fails = []
    for f, t in graph_files.items():
        ls = listers.get(f)
        if not ls:
            fails.append(f"(a) {t['name']} ({t['file']}) is not listed by Isabelle")
        elif not any(t["session"] in gr.requirements(s) for s in ls):
            fails.append(f"(a) {t['name']} is listed under {', '.join(sorted(ls))}, "
                         f"none of which requires {t['session']}")

    l4v_root = os.path.realpath(gr.l4v) + os.sep
    full = set(stage_sessions) | set(loaded)
    left_out = defaultdict(list)
    for f in listers:
        if not f.startswith(l4v_root) or f in graph_files:
            continue
        try:
            owner = gr.owner(os.path.normpath(os.path.join(gr.l4v, f[len(l4v_root):])))
        except GraphError as e:
            fails.append(f"(b) {f[len(l4v_root):]}: {e}")
            continue
        if owner in full:
            fails.append(f"(b) l4v/{f[len(l4v_root):]} of {owner} is listed by Isabelle but not in the graph")
        else:
            left_out[owner].append(f[len(l4v_root):])

    # (c) Names and direct imports, from Isabelle's Sessions.deps.
    run = subprocess.run(["isabelle", "scala", os.path.join(HERE, "isabelle_imports.scala"), a.l4v]
                         + selected, capture_output=True, text=True, env=env)
    isa_by_file, file_of = {}, {}
    for line in run.stdout.splitlines():
        if line.startswith("*** "):
            fails.append(f"(c) Sessions.deps: {line[4:]}")
            continue
        parts = line.split("\t")
        if len(parts) != 3:
            fails.append(f"(c) unexpected output of isabelle_imports.scala: {line!r}")
            continue
        thy, path, imps = parts
        if path:
            f = os.path.realpath(path)
            isa_by_file[f] = (thy, imps.split())
            file_of[thy] = f
    if run.returncode != 0 and not fails:
        fails.append(f"(c) isabelle_imports.scala failed: {run.stderr.strip()[-1500:]}")
    edges = 0
    for f, t in graph_files.items():
        if f not in isa_by_file:
            fails.append(f"(c) Sessions.deps does not load {t['name']}")
            continue
        thy, imps = isa_by_file[f]
        if thy != t["name"] and not ("." not in thy and t["name"] == f"{t['session']}.{thy}"):
            fails.append(f"(c) Isabelle names {t['file']} {thy}, the graph {t['name']}")
        isa_imports = set()
        for n in imps:
            if n == "Pure" or n.startswith("Pure."):
                continue
            if n not in file_of:
                fails.append(f"(c) {t['name']} imports {n}, whose file Sessions.deps does not give")
                continue
            isa_imports.add(file_of[n])
        ours = {absolute(by_name[n]["file"]) for n in t["imports"]}
        edges += len(ours)
        if ours != isa_imports:
            rel = lambda fs: sorted(os.path.basename(x)[:-4] for x in fs)
            fails.append(f"(c) imports of {t['name']} differ: only in the graph {rel(ours - isa_imports)}, "
                         f"only in Isabelle {rel(isa_imports - ours)}")

    print(f"Isabelle listed {len(listed_sessions)} sessions and {len(listers)} theory files; "
          f"the graph holds {len(graph_files)} theories")
    print(f"(c) Sessions.deps gives {len(isa_by_file)} theories; compared the names and "
          f"{edges} direct imports of the {len(graph_files)} theories of the graph")
    if left_out:
        n = sum(len(v) for v in left_out.values())
        print(f"(b) {n} l4v theories of sessions the graph reaches only through imports are not in it:")
        for s in sorted(left_out):
            print(f"    {s}: {', '.join(sorted(os.path.basename(p)[:-4] for p in left_out[s]))}")
    if fails:
        print("FAIL: the graph and Isabelle disagree:", file=sys.stderr)
        print("\n".join("  " + x for x in fails), file=sys.stderr)
        return 1
    print("OK: Isabelle agrees with the graph")
    return 0


if __name__ == "__main__":
    sys.exit(main())
