#!/usr/bin/env python3
"""Theory dependency graph of Isabelle/HOL and l4v for one architecture.

Reads the ROOT files of Isabelle and of l4v, resolves the imports of every
theory that the stages or the S6 candidates reach, and writes the graph
(JSON), the page (HTML) and the generated part of the README.

    theory_graph.py --isabelle ISABELLE_HOME --isabelle-id IDENTIFIER --l4v L4V_DIR
                    [--config FILE] [--json FILE] [--page FILE] [--readme FILE]

L4V_DIR must be a git checkout of l4v at the pinned commit in which the
design spec has been generated (`make design` in spec/design); build.sh
prepares one. The rules are described in docs/graph/README.md.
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
REPO = os.path.dirname(os.path.dirname(HERE))
STAGES = ["S1", "S2", "S3", "S4", "S5", "S6"]
BEGIN = "<!-- theory-graph:begin -->"
END = "<!-- theory-graph:end -->"


class GraphError(Exception):
    pass


# ---------------------------------------------------------------- text helpers

CARTOUCHE_OPEN = ("\\<open>", "‹")
CARTOUCHE_CLOSE = ("\\<close>", "›")
HEADER_END = {"begin", "keywords", "abbrevs"}


def clean_source(s):
    """Isabelle source with comments and cartouches replaced by a space.

    One pass, as Isabelle's lexer reads it: comments nest and hide
    everything inside them; cartouches (in either encoding) nest and hide
    everything inside them, comment markers included; quoted strings are
    kept whole, so comment markers inside them stay text.
    """
    out, i, n = [], 0, len(s)
    while i < n:
        if s.startswith("(*", i):
            depth, i = 1, i + 2
            while i < n and depth:
                if s.startswith("(*", i):
                    depth, i = depth + 1, i + 2
                elif s.startswith("*)", i):
                    depth, i = depth - 1, i + 2
                else:
                    i += 1
            if depth:
                raise GraphError("unterminated comment")
            out.append(" ")
        elif s.startswith(CARTOUCHE_OPEN, i):
            depth = 0
            while i < n:
                o = next((t for t in CARTOUCHE_OPEN if s.startswith(t, i)), None)
                c = None if o else next((t for t in CARTOUCHE_CLOSE if s.startswith(t, i)), None)
                if o:
                    depth, i = depth + 1, i + len(o)
                elif c:
                    depth, i = depth - 1, i + len(c)
                    if depth == 0:
                        break
                else:
                    i += 1
            if depth:
                raise GraphError("unterminated cartouche")
            out.append(" ")
        elif s[i] == '"':
            j = i + 1
            while j < n and s[j] != '"':
                j += 2 if s[j] == "\\" else 1
            out.append(s[i:j + 1])
            i = j + 1
        else:
            out.append(s[i])
            i += 1
    return "".join(out)


def parse_header(text, expected):
    """The imports of the theory header in `text`, which must name `expected`."""
    toks = [t for t in re.findall(r'"(?:[^"\\]|\\.)*"|[^\s"]+', clean_source(text))
            if t != "\\<comment>"]
    if "theory" not in toks:
        raise GraphError("no theory header")
    i = toks.index("theory")
    if i + 2 >= len(toks):
        raise GraphError("the theory header is cut short")
    name = unquote(toks[i + 1])
    if name != expected:
        raise GraphError(f"the header names theory {name}, not {expected}")
    if toks[i + 2] in HEADER_END:
        return []
    if toks[i + 2] != "imports":
        raise GraphError(f"cannot read the header of {name}: {toks[i + 2]} after the name")
    imports = []
    for t in toks[i + 3:]:
        if t in HEADER_END:
            return imports
        imports.append(unquote(t))
    raise GraphError(f"the header of {name} has no begin")


def read_text(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def count_lines(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return sum(1 for _ in f)


def unquote(t):
    return t[1:-1] if t.startswith('"') and t.endswith('"') else t


TOKEN = re.compile(r'"[^"]*"|[=+()\[\],]|[^\s"=+()\[\],]+')
SECTION = {"description", "options", "sessions", "directories", "theories",
           "document_theories", "document_files", "export_files",
           "export_classpath", "session", "chapter", "chapter_definition"}


# ---------------------------------------------------------------- the graph

class Graph:
    def __init__(self, isabelle, l4v, config):
        self.isa = os.path.normpath(os.path.abspath(isabelle))
        self.l4v = os.path.normpath(os.path.abspath(l4v))
        self.cfg = config
        self.arch = config["arch"]
        self.vars = {"L4V_ARCH": self.arch, "ISABELLE_HOME": self.isa}
        self.sessions = {}          # name -> session record
        self.dir_owner = defaultdict(list)
        self.globals = {}           # global theory name -> file
        self.theories = {}          # file -> record
        self.errors = []
        cb = config["c_build"]
        self.c_build = {self.l4v_path(t["path"]) + ".thy": t["imports"] for t in cb["theories"]}
        self.c_build_dirs = {self.l4v_path(p) for p in cb["directories"]}
        self.tracked = self.git_tracked()

    # ---- paths

    def subst(self, s):
        return re.sub(r"\$(\w+)", lambda m: self.vars.get(m.group(1), m.group(0)), s)

    def l4v_path(self, rel):
        return os.path.normpath(os.path.join(self.l4v, self.subst(rel)))

    def rel(self, path):
        if path == self.l4v or path.startswith(self.l4v + os.sep):
            return "l4v/" + os.path.relpath(path, self.l4v)
        if path == self.isa or path.startswith(self.isa + os.sep):
            return "isabelle/" + os.path.relpath(path, self.isa)
        raise GraphError(f"file outside Isabelle and l4v: {path}")

    def exists(self, path):
        return path in self.c_build or os.path.isfile(path)

    def git_tracked(self):
        out = subprocess.run(["git", "-C", self.l4v, "ls-files", "-z"],
                             capture_output=True, check=True).stdout
        return {os.path.normpath(os.path.join(self.l4v, p.decode()))
                for p in out.split(b"\0") if p}

    # ---- ROOT files

    def read_roots(self, d):
        if os.path.isfile(os.path.join(d, "ROOT")):
            self.parse_root(os.path.join(d, "ROOT"))
        if os.path.isfile(os.path.join(d, "ROOTS")):
            for line in read_text(os.path.join(d, "ROOTS")).splitlines():
                line = line.split("#")[0].strip()
                if line:
                    self.read_roots(os.path.normpath(os.path.join(d, line)))

    def parse_root(self, path):
        try:
            text = clean_source(read_text(path))
        except GraphError as e:
            raise GraphError(f"{path}: {e}")
        toks = [t for t in TOKEN.findall(text) if t != "\\<comment>"]
        base = os.path.dirname(path)
        i = 0
        while i < len(toks):
            if toks[i] != "session":
                i += 1
                continue
            name = unquote(toks[i + 1])
            i += 2
            if toks[i] == "(":
                i = toks.index(")", i) + 1
            sdir = "."
            if toks[i] == "in":
                sdir = unquote(toks[i + 1])
                i += 2
            if toks[i] != "=":
                raise GraphError(f"{path}: cannot parse session {name}")
            i += 1
            parent = None
            if i + 1 < len(toks) and toks[i + 1] == "+":
                parent = unquote(toks[i])
                i += 2
            sd = os.path.normpath(os.path.join(base, self.subst(sdir)))
            s = dict(name=name, root_file=self.rel(path), parent=parent,
                     deps=[], dirs=[sd], roots=[])
            while i < len(toks) and toks[i] not in ("session", "chapter", "chapter_definition"):
                kw = toks[i]
                i += 1
                if kw not in ("sessions", "directories", "theories"):
                    while i < len(toks) and toks[i] not in SECTION:
                        i += 1
                    continue
                opts = []
                if i < len(toks) and toks[i] == "[":
                    j = toks.index("]", i)
                    opts = toks[i + 1:j]
                    i = j + 1
                conditional = "condition" in opts
                while i < len(toks) and toks[i] not in SECTION:
                    t = toks[i]
                    i += 1
                    if t == "(":
                        j = toks.index(")", i)
                        if kw == "theories" and "global" in toks[i:j] and s["roots"] and not conditional:
                            s["roots"][-1]["global_theory"] = True
                        i = j + 1
                        continue
                    if kw == "sessions":
                        s["deps"].append(unquote(t))
                    elif kw == "directories":
                        s["dirs"].append(os.path.normpath(os.path.join(sd, self.subst(unquote(t)))))
                    elif not conditional:
                        s["roots"].append(dict(name=unquote(t), global_theory=False))
            if name in self.sessions:
                raise GraphError(f"session {name} defined twice")
            self.sessions[name] = s
            for d in s["dirs"]:
                self.dir_owner[d].append(name)

    # ---- sessions

    def requirements(self, name):
        """The session, its ancestors and the sessions they name under `sessions`."""
        seen, todo = [], [name]
        while todo:
            n = todo.pop()
            if n in seen or n not in self.sessions:
                continue
            seen.append(n)
            s = self.sessions[n]
            if s["parent"]:
                todo.append(s["parent"])
            todo.extend(s["deps"])
        return seen

    def missing_dirs(self, name):
        return [self.rel(d) for d in self.sessions[name]["dirs"]
                if not os.path.isdir(d) and d not in self.c_build_dirs]

    def status(self, name):
        if name not in self.sessions:
            return "unknown", "not defined in any ROOT file"
        if name in self.cfg["broken_upstream"]:
            return "broken", self.cfg["broken_upstream"][name]
        for r in self.requirements(name):
            m = self.missing_dirs(r)
            if m:
                return "unavailable", f"no {self.arch} version: {r} needs {', '.join(m)}"
        return "available", ""

    def owner(self, path):
        owners = self.dir_owner.get(os.path.dirname(path), [])
        if len(owners) != 1:
            raise GraphError(f"{self.rel(path)}: its directory belongs to "
                             f"{len(owners)} sessions ({', '.join(owners) or 'none'})")
        return owners[0]

    # ---- import resolution, in Isabelle's order

    def find_in_dirs(self, dirs, base):
        hits = [os.path.normpath(os.path.join(d, base + ".thy")) for d in dirs]
        hits = [h for h in hits if self.exists(h)]
        if len(hits) > 1:
            raise GraphError(f"theory {base} is ambiguous: {', '.join(map(self.rel, hits))}")
        return hits[0] if hits else None

    def resolve(self, tok, from_dir, session):
        """The file a theory import names, None for Pure, or raise GraphError."""
        tok = self.subst(tok)
        if tok.startswith("~~/"):
            p = os.path.normpath(os.path.join(self.isa, tok[3:] + ".thy"))
            if self.exists(p):
                return p
            raise GraphError(f"no file {self.rel(p)}")
        if "/" in tok:
            p = os.path.normpath(os.path.join(from_dir, tok + ".thy"))
            if self.exists(p):
                return p
            raise GraphError(f"no file {self.rel(p)}")
        if tok == "Pure" or tok.startswith("Pure."):
            return None
        if "." in tok:
            q, base = tok.split(".", 1)
            if q not in self.sessions:
                raise GraphError(f"unknown session {q}")
            f = self.find_in_dirs(self.sessions[q]["dirs"], base)
            if f:
                return f
            raise GraphError(f"no theory {base} in the directories of {q}")
        if tok in self.globals:
            return self.globals[tok]
        f = self.find_in_dirs(self.sessions[session]["dirs"], tok)
        if f:
            return f
        p = os.path.normpath(os.path.join(from_dir, tok + ".thy"))
        if self.exists(p):
            return p
        raise GraphError(f"not found in the directories of {session} or next to the importing file")

    # ---- theories

    def load(self, roots):
        todo = list(roots)
        while todo:
            p = todo.pop()
            if p in self.theories:
                continue
            sess = self.owner(p)
            base = os.path.basename(p)[:-4]
            rec = dict(name=f"{sess}.{base}", session=sess, file=self.rel(p), imports=[])
            self.theories[p] = rec
            if p in self.c_build and not os.path.isfile(p):
                # Not built: the imports its generator writes, size unknown.
                rec.update(lines=0, generated="C build")
                toks = self.c_build[p]
            else:
                rec["lines"] = count_lines(p)
                in_l4v = p.startswith(self.l4v + os.sep)
                rec["generated"] = ("C build" if p in self.c_build else
                                    "design spec" if in_l4v and p not in self.tracked else "")
                try:
                    toks = parse_header(read_text(p), base)
                except GraphError as e:
                    self.errors.append(f"{rec['file']}: {e}")
                    toks = []
            for tok in toks:
                try:
                    q = self.resolve(tok, os.path.dirname(p), sess)
                except GraphError as e:
                    self.errors.append(f"{rec['file']}: import {tok}: {e}")
                    continue
                if q is not None:
                    rec["imports"].append(q)
                    todo.append(q)

    def session_roots(self, name):
        s = self.sessions[name]
        out = []
        for r in s["roots"]:
            try:
                f = self.resolve(r["name"], s["dirs"][0], name)
            except GraphError as e:
                self.errors.append(f"ROOT of {name}: theory {r['name']}: {e}")
                continue
            if f is not None:
                out.append(f)
        return out

    def closure(self, roots):
        seen, todo = set(), list(roots)
        while todo:
            p = todo.pop()
            if p in seen:
                continue
            seen.add(p)
            todo.extend(self.theories[p]["imports"])
        return seen

    # ---- the whole run

    def build(self):
        self.read_roots(self.isa)
        self.read_roots(self.l4v)
        for s in self.sessions.values():
            for r in s["roots"]:
                if r["global_theory"]:
                    f = self.find_in_dirs(s["dirs"], r["name"])
                    if f:
                        self.globals[r["name"]] = f

        cfg = self.cfg
        grouped = [n for g in cfg["candidate_groups"] for n in g["sessions"]]
        proof_sessions = [n for n, s in self.sessions.items() if s["root_file"] == "l4v/proof/ROOT"]
        missing = sorted(set(proof_sessions) - set(grouped))
        if missing:
            raise GraphError(f"sessions of l4v/proof/ROOT in no candidate group: {', '.join(missing)}")
        for n in grouped + [n for st in cfg["stages"].values() for n in st.get("sessions", [])]:
            if n not in self.sessions:
                raise GraphError(f"config names an unknown session: {n}")
        for n in cfg["stages"]["S6"]["sessions"]:
            if n not in grouped:
                raise GraphError(f"S6 session {n} is in no candidate group")
            st, why = self.status(n)
            if st != "available":
                raise GraphError(f"S6 session {n} is {st}: {why}")

        stage_roots = {}
        for k in STAGES:
            spec = cfg["stages"][k]
            roots = []
            for t in spec.get("theories", []):
                roots.append(self.resolve(t, self.isa, t.split(".")[0]))
            for n in spec.get("sessions", []):
                roots += self.session_roots(n)
            stage_roots[k] = roots
        self.cand = {}
        for g in cfg["candidate_groups"]:
            for n in g["sessions"]:
                st, why = self.status(n)
                roots = self.session_roots(n) if st == "available" else []
                self.cand[n] = dict(group=g["name"], status=st, reason=why, roots=roots)
        for roots in list(stage_roots.values()) + [c["roots"] for c in self.cand.values()]:
            self.load(roots)
        if self.errors:
            raise GraphError("unresolved imports:\n  " + "\n  ".join(self.errors))

        closures = {k: self.closure(v) for k, v in stage_roots.items()}
        for p, rec in self.theories.items():
            rec["stage"] = next((k for k in STAGES if p in closures[k]), None)
            rec["essential"] = p in closures["S6"]
        self.stage_roots = stage_roots
        self.closures = closures
        self.check_invariants()

    def check_invariants(self):
        # Acyclic, by depth-first search.
        state = {}
        for start in self.theories:
            if start in state:
                continue
            stack = [(start, iter(self.theories[start]["imports"]))]
            state[start] = 1
            while stack:
                node, it = stack[-1]
                nxt = next(it, None)
                if nxt is None:
                    state[node] = 2
                    stack.pop()
                elif state.get(nxt) == 1:
                    raise GraphError(f"import cycle through {self.theories[nxt]['name']}")
                elif nxt not in state:
                    state[nxt] = 1
                    stack.append((nxt, iter(self.theories[nxt]["imports"])))
        order = {k: i for i, k in enumerate(STAGES)}
        for rec in self.theories.values():
            if rec["stage"] is None:
                continue
            for q in rec["imports"]:
                st = self.theories[q]["stage"]
                if st is None or order[st] > order[rec["stage"]]:
                    raise GraphError(f"{rec['name']} ({rec['stage']}) imports "
                                     f"{self.theories[q]['name']} ({st})")
        # Every stage sits on the one before: from S2 on, the closure of a
        # stage holds theories of the stage before. (The closures are not
        # nested: S3 holds all of Word_Lib, including theories such as
        # Word_Lib.Examples that no later stage imports.)
        for a, b in zip(STAGES[:5], STAGES[1:6]):
            if not any(self.theories[p]["stage"] == a for p in self.closures[b]):
                raise GraphError(f"stage {b} imports nothing of stage {a}")

    # ---- outputs

    def name(self, p):
        return self.theories[p]["name"]

    def graph_json(self, isabelle_id):
        cfg = self.cfg
        th = sorted(self.theories.values(), key=lambda r: r["name"])
        names = [r["name"] for r in th]
        if len(set(names)) != len(names):
            raise GraphError("two theories share a name")
        theories = [dict(name=r["name"], session=r["session"], stage=r["stage"],
                         essential=r["essential"], file=r["file"], lines=r["lines"],
                         generated=r["generated"],
                         imports=sorted({self.name(q) for q in r["imports"]}))
                    for r in th]
        stages = {}
        for k in STAGES:
            members = [r for r in self.theories.values() if r["stage"] == k]
            stages[k] = dict(title=cfg["stages"][k]["title"],
                             roots=sorted({self.name(p) for p in self.stage_roots[k]}),
                             theories=len(members), lines=sum(r["lines"] for r in members),
                             essential=sum(1 for r in members if r["essential"]))
        used = {r["session"] for r in self.theories.values()} | set(self.cand)
        sessions = []
        for n in sorted(used):
            s = self.sessions[n]
            st, why = self.status(n)
            sessions.append(dict(name=n, parent=s["parent"], sessions=sorted(s["deps"]),
                                 root_file=s["root_file"], status=st, reason=why))
        cands = {n: dict(group=c["group"], status=c["status"], reason=c["reason"],
                         roots=sorted({self.name(p) for p in c["roots"]}))
                 for n, c in self.cand.items()}
        return dict(
            source=dict(isabelle=isabelle_id, l4v=cfg["pins"]["l4v"],
                        manifest=cfg["pins"]["manifest"], manifest_date=cfg["pins"]["manifest_date"],
                        arch=self.arch,
                        design_spec="generated by `make design` in l4v's spec/design"),
            stages=stages,
            s6=dict(chosen=cfg["stages"]["S6"]["sessions"], candidates=cands,
                    groups=[dict(name=g["name"], about=g["about"], sessions=g["sessions"])
                            for g in cfg["candidate_groups"]]),
            sessions=sessions,
            theories=theories)


# ---------------------------------------------------------------- page and README

def page_data(g):
    """A compact form of the graph for the page: imports as indices."""
    idx = {t["name"]: i for i, t in enumerate(g["theories"])}
    return dict(
        source=g["source"],
        theories=[[t["name"], t["session"], t["stage"] or "", t["lines"], t["generated"],
                   [idx[n] for n in t["imports"]], t["file"], 1 if t["essential"] else 0]
                  for t in g["theories"]],
        stages={k: dict(title=v["title"], roots=[idx[n] for n in v["roots"]])
                for k, v in g["stages"].items()},
        candidates={k: dict(group=v["group"], status=v["status"], reason=v["reason"],
                            roots=[idx[n] for n in v["roots"]])
                    for k, v in g["s6"]["candidates"].items()},
        groups=g["s6"]["groups"],
        chosen=g["s6"]["chosen"],
        sessions=g["sessions"])


def session_diagram(g):
    """Mermaid flowchart of the sessions holding essential theories."""
    th = {t["name"]: t for t in g["theories"]}
    order = {k: i for i, k in enumerate(STAGES)}
    ess = [t for t in g["theories"] if t["essential"]]
    per = defaultdict(list)
    for t in ess:
        per[t["session"]].append(t)
    edges = set()
    for t in ess:
        for n in t["imports"]:
            a, b = t["session"], th[n]["session"]
            if a != b:
                edges.add((a, b))
    adj = defaultdict(set)
    for a, b in edges:
        adj[a].add(b)

    def reaches(a, b, skip):
        seen, todo = set(), [x for x in adj[a] if (a, x) != skip]
        while todo:
            x = todo.pop()
            if x == b:
                return True
            if x not in seen:
                seen.add(x)
                todo.extend(adj[x])
        return False

    reduced = sorted((a, b) for a, b in edges if not reaches(a, b, (a, b)))

    def main_stage(s):
        """The stage of most of the session's needed theories, the earlier on a tie."""
        counts = defaultdict(int)
        for t in per[s]:
            counts[t["stage"]] += 1
        return min(counts, key=lambda k: (-counts[k], order[k]))

    names = sorted(per, key=lambda s: (order[main_stage(s)], s))
    ids = {s: f"n{i}" for i, s in enumerate(names)}
    out = ["```mermaid", "flowchart BT"]
    for s in names:
        stages = sorted({t["stage"] for t in per[s]}, key=order.get)
        span = stages[0] if len(stages) == 1 else f"{stages[0]} to {stages[-1]}"
        n = len(per[s])
        out.append(f'    {ids[s]}["{s}<br/>{n} {"theory" if n == 1 else "theories"}, {span}"]'
                   f":::{main_stage(s).lower()}")
    for a, b in reduced:
        out.append(f"    {ids[b]} --> {ids[a]}")
    colours = {"s1": "#c9d8f6", "s2": "#c3e8e1", "s3": "#ddd2f6", "s4": "#f6dfbf",
               "s5": "#f6ccd8", "s6": "#d5dbe5"}
    for k, v in colours.items():
        out.append(f"    classDef {k} fill:{v},stroke:#4b5a72,color:#1b2230")
    out.append("```")
    return out


def readme_section(g):
    fmt = "{:,}".format
    lines = [BEGIN,
             "<!-- Generated by docs/graph/build.sh from docs/graph/config.json. Do not edit by hand. -->",
             "",
             "| Stage | Scope | Theories | Lines | Needed by the S6 sessions |",
             "| --- | --- | --- | --- | --- |"]
    tot = [0, 0, 0]
    for k in STAGES:
        s = g["stages"][k]
        lines.append(f"| {k} | {s['title']} | {fmt(s['theories'])} | {fmt(s['lines'])} | {fmt(s['essential'])} |")
        tot = [tot[0] + s["theories"], tot[1] + s["lines"], tot[2] + s["essential"]]
    lines.append(f"| All | | {fmt(tot[0])} | {fmt(tot[1])} | {fmt(tot[2])} |")
    cb = [t["name"] for t in g["theories"] if t["generated"] == "C build" and t["lines"] == 0]
    chosen = "S6 is " + ", ".join(f"`{n}`" for n in g["s6"]["chosen"]) + ". "
    unsized = (f"The lines leave out the {len(cb)} theories that only the seL4 C build creates "
               f"({', '.join(f'`{n}`' for n in cb)}), whose size is known only after that build. "
               if cb else "")
    sources = (f"Sources: {g['source']['isabelle']}, l4v at {g['source']['l4v'][:9]} "
               f"(seL4's verification manifest of {g['source']['manifest_date']}), "
               f"`L4V_ARCH={g['source']['arch']}`. "
               "The diagram shows the sessions that hold the needed theories; "
               "an arrow points from a session to a session that imports from it.")
    lines += ["", chosen + unsized + sources, ""]
    lines += session_diagram(g)
    lines.append(END)
    return lines


def write_readme(path, section):
    text = read_text(path)
    if text.count(BEGIN) != 1 or text.count(END) != 1:
        raise GraphError(f"{path} must hold the markers {BEGIN} and {END} once each")
    head, rest = text.split(BEGIN)
    _, tail = rest.split(END)
    new = head + "\n".join(section) + tail
    with open(path, "w", encoding="utf-8") as f:
        f.write(new)


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--isabelle", required=True, help="ISABELLE_HOME")
    ap.add_argument("--isabelle-id", required=True, help="ISABELLE_IDENTIFIER, checked against the pin")
    ap.add_argument("--l4v", required=True, help="l4v checkout at the pin, with the design spec generated")
    ap.add_argument("--config", default=os.path.join(HERE, "config.json"))
    ap.add_argument("--json", default=os.path.join(HERE, "graph.json"))
    ap.add_argument("--page", default=os.path.join(HERE, "out", "theory-graph.html"))
    ap.add_argument("--template", default=os.path.join(HERE, "template.html"))
    ap.add_argument("--readme", default=os.path.join(REPO, "README.md"))
    a = ap.parse_args()

    with open(a.config, encoding="utf-8") as f:
        cfg = json.load(f)
    try:
        if a.isabelle_id != cfg["pins"]["isabelle"]:
            raise GraphError(f"Isabelle is {a.isabelle_id}, the pin is {cfg['pins']['isabelle']}")
        head = subprocess.run(["git", "-C", a.l4v, "rev-parse", "HEAD"],
                              capture_output=True, text=True, check=True).stdout.strip()
        if head != cfg["pins"]["l4v"]:
            raise GraphError(f"l4v is at {head}, the pin is {cfg['pins']['l4v']}")
        gr = Graph(a.isabelle, a.l4v, cfg)
        gr.build()
        g = gr.graph_json(a.isabelle_id)
    except GraphError as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 1

    with open(a.json, "w", encoding="utf-8") as f:
        f.write(json.dumps(g, indent=1, sort_keys=True, ensure_ascii=False) + "\n")
    os.makedirs(os.path.dirname(a.page), exist_ok=True)
    tpl = read_text(a.template)
    if tpl.count("/*DATA*/") != 1:
        print("FAIL: the template must hold /*DATA*/ once", file=sys.stderr)
        return 1
    with open(a.page, "w", encoding="utf-8") as f:
        f.write(tpl.replace("/*DATA*/", json.dumps(page_data(g), separators=(",", ":"), ensure_ascii=False)))
    try:
        write_readme(a.readme, readme_section(g))
    except GraphError as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 1

    st = g["stages"]
    print(f"read {a.isabelle_id} and l4v at {head}, L4V_ARCH={cfg['arch']}")
    print("theories per stage: " + ", ".join(f"{k} {st[k]['theories']}" for k in STAGES)
          + f"; {sum(1 for t in g['theories'] if t['stage'] is None)} only in other candidates")
    print(f"essential (needed by S6 = {', '.join(g['s6']['chosen'])}): "
          f"{sum(1 for t in g['theories'] if t['essential'])}")
    print("unresolved imports: 0")
    print("C-build placeholders: " + ", ".join(t["name"] for t in g["theories"] if t["generated"] == "C build"))
    print(f"design-spec theories (generated): {sum(1 for t in g['theories'] if t['generated'] == 'design spec')}")
    for k in ("unavailable", "broken"):
        ns = [n for n, c in g["s6"]["candidates"].items() if c["status"] == k]
        print(f"{k} candidates: {', '.join(ns) or 'none'}")
    print(f"wrote {os.path.relpath(a.json, REPO)}, {os.path.relpath(a.page, REPO)} and the README section")
    return 0


if __name__ == "__main__":
    sys.exit(main())
