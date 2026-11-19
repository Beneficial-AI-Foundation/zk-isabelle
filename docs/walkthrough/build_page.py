"""Build the zk-isabelle walkthrough page from the real files in the repo.

Run it through build.sh, which captures the tool outputs first:

Usage: python3 -I build_page.py REPO_DIR DATA_DIR RAW_DIR OUT_HTML
  REPO_DIR  the zk-isabelle checkout
  DATA_DIR  captured tool outputs: build_log.txt, kocheck.txt, kocheck-broken.txt,
            execute.txt, execute-broken.txt, verify.txt, binding.txt, and
            commit.txt (the full hash of the commit the page links to)
  RAW_DIR   the raw (unnormalised) exporter output for Pure

Every code panel is read from a file or a captured output, and every coloured
row of the statement trace is checked against its source. GitHub links are
pinned to the commit in commit.txt, and the build fails if a linked file
differs from that commit. The descriptive text (and a few measured numbers,
such as the proving time and the cycle count of Pure alone) is written for
the demo lemma imp_distrib.
"""

import html
import json
import re
import sys
from pathlib import Path

repo, data, raw, out = (Path(p) for p in sys.argv[1:5])


def read(p):
    return Path(p).read_text()


def esc(s):
    return html.escape(s, quote=False)


SYMBOLS = {
    r"\<Longrightarrow>": "⟹",
    r"\<rightarrow>": "→",
    r"\<open>": "‹",
    r"\<close>": "›",
    r"\<lbrakk>": "⟦",
    r"\<rbrakk>": "⟧",
    r"\<^bold>\<lambda>": "λ",
    r"\<lambda>": "λ",
    r"\<bullet>": "∙",
    r"\<^item>": "•",
    r"\<^ML>": "",
}


def isa(s):
    for k, v in SYMBOLS.items():
        s = s.replace(k, v)
    return s


def code(text, marks=(), cls=""):
    """Escape text and wrap each marked phrase (exact substring) in <mark>."""
    e = esc(text)
    for m in marks:
        em = esc(m)
        if em not in e:
            raise SystemExit(f"mark not found: {m!r}")
        e = e.replace(em, f"<mark>{em}</mark>")
    return f'<pre class="code {cls}"><code>{e}</code></pre>'


def panel(name, body, tag="", note="", href=None, extra=()):
    t = f'<span class="tag">{tag}</span>' if tag else ""
    n = f'<span class="note">{esc(note)}</span>' if note else ""
    nm = link(name, href, "fname") if href else f'<span class="fname">{esc(name)}</span>'
    x = "".join(f'<span class="note">{link(lbl, tgt)}</span>' for lbl, tgt in extra)
    return f'<figure class="panel"><figcaption>{nm}{n}{x}{t}</figcaption>{body}</figure>'


REPO_URL = "https://github.com/Beneficial-AI-Foundation/zk-isabelle"
SHA = (data / "commit.txt").read_text().strip()
_checked_paths = set()

def _check_committed(path):
    if path in _checked_paths:
        return
    import subprocess
    r = subprocess.run(["git", "-C", str(repo), "diff", "--quiet", SHA, "--", path])
    if r.returncode != 0:
        raise SystemExit(f"{path} differs from commit {SHA}; commit it before linking")
    _checked_paths.add(path)

def src(path, first=None, last=None):
    """Permalink to `path` at SHA; with markers, to the lines from the unique line
    containing `first` to the first line at or after it containing `last`."""
    _check_committed(path)
    url = f"{REPO_URL}/blob/{SHA}/{path}"
    if first is None:
        return url, ""
    lines = (repo / path).read_text().splitlines()
    hits = [i for i, l in enumerate(lines) if first in l]
    if len(hits) != 1:
        raise SystemExit(f"{path}: marker {first!r} found {len(hits)} times")
    a = hits[0]
    b = a
    if last is not None:
        b = next(i for i in range(a, len(lines)) if last in lines[i])
    if a == b:
        return f"{url}#L{a + 1}", f"L{a + 1}"
    return f"{url}#L{a + 1}-L{b + 1}", f"L{a + 1}–{b + 1}"

def link(label, target, cls=""):
    url, lines = target
    suffix = f' <span class="lines">{lines}</span>' if lines else ""
    c = f' class="{cls}"' if cls else ""
    return f'<a{c} href="{url}" target="_blank" rel="noopener">{esc(label)}{suffix}</a>'

def result(ok, label, text):
    cls = "ok" if ok else "bad"
    return f'<div class="result {cls}"><span class="pill">{esc(label)}</span><code>{esc(text)}</code></div>'


# ------------------------------------------------------------- sources

root_file = read(repo / "isabelle/ROOT")
root_session = root_file[root_file.index("session ZK_Demo"):].rstrip()

thy = read(repo / "isabelle/Demo.thy")
thy_lemma = isa(thy[: thy.index("qed\n") + 4]).rstrip()

log = read(data / "build_log.txt")
proof_term = isa(re.search(r"full proof term:\n(.*?)\nOutput", log, re.S).group(1)).strip()
statement_isa = isa(re.search(r"imp_distrib: (.*?)\nOutput", log, re.S).group(1))
statement_isa = " ".join(statement_isa.split())
axioms_used = re.search(r"uses axioms: (.*)", log).group(1).strip()

sttfa = read(repo / "examples/pure/STTfa.dk").rstrip()
pure = read(repo / "examples/pure/Pure.dk").splitlines()
pure_axioms = "\n".join(pure[pure.index("(; Axioms ;)") : pure.index("(; Definitional theorems ;)")]).rstrip()
pure_protect = next(l for l in pure if l.startswith("thm protectD "))

raw_pure = read(raw / "Pure.dk").splitlines()
raw_head = "\n".join(raw_pure[:2])
raw_equal_elim = next(l for l in raw_pure if l.startswith("equal_elim "))
norm_head = "\n".join(pure[:2])
norm_equal_elim = next(l for l in pure if l.startswith("equal_elim "))

demo = read(repo / "examples/demo/ZK_Demo_Demo.dk")
demo_thms = "\n".join(l for l in demo.splitlines() if l.startswith("thm "))
imp_line = next(l for l in demo.splitlines() if l.startswith("thm imp_distrib "))
broken = read(repo / "examples/demo/broken/ZK_Demo_Demo.dk")
broken_line = next(l for l in broken.splitlines() if l.startswith("thm imp_distrib "))
proof_part = imp_line[imp_line.index(":= ") :]
broken_part = broken_line[broken_line.index(":= ") :]


def wrap_dk(line, width=86):
    """Break a long Dedukti line at spaces for display."""
    words, lines, cur = line.split(" "), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > width:
            lines.append(cur)
            cur = "    " + w
        else:
            cur = f"{cur} {w}" if cur else w
    lines.append(cur)
    return "\n".join(lines)


journal = json.loads(read(repo / "zk/receipts/imp_distrib.journal.json"))
stats = json.loads(read(repo / "zk/receipts/imp_distrib.stats.json"))
image_id = read(repo / "zk/receipts/image-id.txt").strip()
policy = json.loads(read(repo / "zk/policy/pure.json"))

prf_decls = [d for d in journal["declarations"] if "(STTfa.Prf" in d["statement"]]
journal_view = {
    "files": journal["files"],
    "eta": journal["eta"],
    "theorem": journal["theorem"],
    "statement": journal["statement"],
    "declarations": [f"… {len(journal['declarations'])} in all; the {len(prf_decls)} whose type is a proof:"]
    + [d["name"] for d in prf_decls],
    "rules": [f"{r['module']}: {r['text']}" for r in journal["rules"]],
}
journal_text = json.dumps(journal_view, indent=2, ensure_ascii=False)

execute = read(data / "execute.txt")
execute_cycles = re.search(r"user cycles:\s+(\d+)", execute).group(1)
execute_time = re.search(r"execute time: (.*)", execute).group(1)
execute_broken = [l for l in read(data / "execute-broken.txt").splitlines() if l.startswith("Error:")][0]
kocheck_broken = [l for l in read(data / "kocheck-broken.txt").splitlines() if l.startswith("Error:")][0]

verify = read(data / "verify.txt").splitlines()
verify_accept = "\n".join(l for l in verify if re.match(r"(receipt|image ID|file|theorem|lean|ACCEPTED)", l))
rejections = [l[len("OK: rejects ") :] for l in verify if l.startswith("OK: rejects ")]

imported = read(repo / "lean/ZkIsabelle/Imported.lean").rstrip()
lakefile = read(repo / "lean/lakefile.lean")
lake_target = lakefile[lakefile.index("target receiptCheck") :].rstrip()
demo_lean = read(repo / "lean/ZkIsabelle/Demo.lean")
demo_lean_body = demo_lean[demo_lean.index("/-- A hypothesis shared") :].rstrip()

binding = read(data / "binding.txt").splitlines()
binding_cases = [l[len("OK: lake build fails with ") :] for l in binding if l.startswith("OK: lake build fails with ")]

commit = read(data / "commit.txt").strip()


def fmt_int(n):
    return f"{int(n):,}"


def kb(n):
    return f"{int(n) / 1000:.0f} KB"


# ----------------------------------------------------------------- page

buildlog_text = "statement:   " + statement_isa + "\nproof term:  " + " ".join(proof_term.split()) + "\naxioms used: " + axioms_used
pure_excerpt = pure_axioms + "\n…\n" + pure_protect
raw_text = raw_head + "\n…\n" + raw_equal_elim
norm_text = norm_head + "\n\n…\n" + norm_equal_elim

def reject_rows(items):
    rows = []
    for it in items:
        what, _, why = it.partition(": ")
        why = why.replace("REJECTED: ", "").replace(str(repo.resolve()) + "/", "")
        rows.append(f"<tr><td>{esc(what)}</td><td><code>{esc(why)}</code></td></tr>")
    return "\n".join(rows)


facts = [
    (kb(len((repo / "examples/pure/Pure.dk").read_bytes())), "Pure.dk, checked in the guest"),
    (f"{int(execute_cycles) / 1e6:.1f} M", "guest cycles"),
    (f"{stats['proving_seconds'] / 60:.1f} min", "CPU proving, 24 cores"),
    (kb(stats["receipt_bytes"]), "succinct receipt"),
    ("< 1 s", "to verify"),
]
facts_html = "\n".join(
    f'<div class="fact"><span class="num">{esc(v)}</span><span class="lbl">{esc(l)}</span></div>' for v, l in facts
)


# ------------------------------------------------- source links (permalinks at SHA)

L_ROOT = src("isabelle/ROOT", "session ZK_Demo", "    Demo")
L_THY = src("isabelle/Demo.thy", "theory Demo", "qed")
L_LEMMA = src("isabelle/Demo.thy", "lemma imp_distrib:", 'shows "PROP C"')
L_ML = src("isabelle/Demo.thy", "ML \\<open>", "\\<close>")
L_STTFA = src("examples/pure/STTfa.dk")
L_PURE_AX = src("examples/pure/Pure.dk", "(; Axioms ;)", "combination :")
X_PROTECT = [("protectD", src("examples/pure/Pure.dk", "thm protectD "))]
L_PURE_HEAD = src("examples/pure/Pure.dk", "(; Theory Pure ;)")
X_EQ_ELIM = [("equal_elim", src("examples/pure/Pure.dk", "equal_elim :"))]
X_NORMALISE = [("rewritten by examples/normalise.sh", src("examples/normalise.sh", "out=\"$(sed", "\"$file\")\""))]
L_DEMO_THM = src("examples/demo/ZK_Demo_Demo.dk", "thm imp_distrib ")
L_BROKEN_THM = src("examples/demo/broken/ZK_Demo_Demo.dk", "thm imp_distrib ")
L_JOURNAL = src("zk/receipts/imp_distrib.journal.json")
L_JOURNAL_STMT = src("zk/receipts/imp_distrib.journal.json", '"theorem":', '"statement":')
L_VERIFY = src("zk/verify.sh", '"$verifier" "${args[@]}"')
L_IMPORTED = src("lean/ZkIsabelle/Imported.lean")
L_AXIOM = src("lean/ZkIsabelle/Imported.lean", "axiom isa_ZK_Demo_imp_distrib")
L_LAKE = src("lean/lakefile.lean", "target receiptCheck", "needs := #[receiptCheck]")
L_DEMO_LEAN = src("lean/ZkIsabelle/Demo.lean", "/-- A hypothesis shared", "#print axioms cases_on")
L_CONTRACTION = src("lean/ZkIsabelle/Demo.lean", "theorem contraction", "isa_ZK_Demo_imp_distrib P P Q h id")
L_MAPPING = src("zk/verifier/src/lean.rs", "//! | Dedukti | Lean |", "STTfa.all a (x : S => P)")
L_POLICY_FILES = src("zk/policy/pure.json", '"prelude"', "],")
L_POLICY_DECLS = src("zk/policy/pure.json", '"declarations"')
L_GUEST = src("zk/methods/guest/src/main.rs", "fn main()")
L_CHECKER = src("zk/checker/src/lib.rs", "pub fn check(")
L_IMAGE_ID = src("zk/receipts/image-id.txt")

# ------------------------------------------------- one statement, end to end

def seg(*parts):
    """parts: strings (plain) or (text, cls) tuples. Returns (html, plain)."""
    h, t = [], []
    for part in parts:
        if isinstance(part, tuple):
            txt, cls = part
            h.append(f'<span class="{cls}">{esc(txt)}</span>')
            t.append(txt)
        else:
            h.append(esc(part))
            t.append(part)
    return "".join(h), "".join(t)

def norm(x):
    return " ".join(x.split())

def must_contain(source, plain, what):
    if norm(plain) not in norm(source):
        raise SystemExit(f"trace row {what} does not match its source")

P1, P2, P3, PC = "p1", "p2", "p3", "pc"

r1_html, r1 = seg('lemma imp_distrib:\n  assumes abc: "', ("PROP A ⟹ PROP B ⟹ PROP C", P1),
                  '"\n    and ab: "', ("PROP A ⟹ PROP B", P2), '"\n    and a: "', ("PROP A", P3),
                  '"\n  shows "', ("PROP C", PC), '"')
must_contain(thy_lemma, r1, "Isabelle source")

r2_html, r2 = seg("⟦", ("⟦PROP ?A; PROP ?B⟧ ⟹ PROP ?C", P1), "; ", ("PROP ?A ⟹ PROP ?B", P2), "; ",
                  ("PROP ?A", P3), "⟧ ⟹ ", ("PROP ?C", PC))
assert r2 == statement_isa, (r2, statement_isa)
proof_line = " ".join(proof_term.split())

r3_html, r3 = seg("thm imp_distrib (A__var : STTfa.El STTfa.prop) (B__var : STTfa.El STTfa.prop)\n    (C__var : STTfa.El STTfa.prop) :\n  STTfa.Prf (STTfa.imp ",
                  ("(STTfa.imp A__var (STTfa.imp B__var C__var))", P1), "\n    (STTfa.imp ",
                  ("(STTfa.imp A__var B__var)", P2), " (STTfa.imp ", ("A__var", P3), " ", ("C__var", PC), ")))")
must_contain(imp_line, r3, "Dedukti")
proof_body_len = len(imp_line) - imp_line.index(":= ") - 3

r4_html, r4 = seg("(A__var : (STTfa.El STTfa.prop) -> (B__var : (STTfa.El STTfa.prop) ->\n  (C__var : (STTfa.El STTfa.prop) -> (STTfa.Prf (STTfa.imp\n    ",
                  ("(STTfa.imp A__var (STTfa.imp B__var C__var))", P1), "\n    (STTfa.imp ",
                  ("(STTfa.imp A__var B__var)", P2), " (STTfa.imp ", ("A__var", P3), " ", ("C__var", PC), ")))))))")
assert norm(r4) == norm(journal["statement"]), "journal statement"

r5_html, r5 = seg("axiom isa_ZK_Demo_imp_distrib :\n  ∀ (A B C : Prop), ", ("(A → B → C)", P1), " → ", ("(A → B)", P2), " → ",
                  ("A", P3), " → ", ("C", PC))
must_contain(imported, r5, "Lean axiom")

contraction = demo_lean[demo_lean.index("theorem contraction"):demo_lean.index("/-- info: 'contraction'")].rstrip()

def trow(stage_cls, stage, where, vis, body_html, extra="", href=None):
    where_html = link(where, href) if href else esc(where)
    return f"""<div class="trow {stage_cls}">
  <div class="tlabel"><span class="tstage">{esc(stage)}</span><span class="twhere">{where_html}</span><span class="tvis">{esc(vis)}</span></div>
  <div class="tcode"><pre class="code"><code>{body_html}</code></pre>{extra}</div>
</div>"""

def tstep(text):
    return f'<div class="tstep"><span aria-hidden="true">↓</span> {text}</div>'

row_isa_src = trow("c-isa", "Isabelle source", "isabelle/Demo.thy", "private", r1_html, href=L_LEMMA)
step_1 = tstep("Isabelle proves it with a two-line Isar proof and, with <code>record_proofs = 2</code>, keeps the full proof term.")
note_2 = '<p class="tnote">proof term: <code>' + esc(proof_line) + '</code></p>'
row_isa_thm = trow("c-isa", "Isabelle theorem", "build log, printed by the ML block in isabelle/Demo.thy", "private", r2_html, note_2, href=L_ML)
step_2 = tstep("<b>isabelle_dedukti</b> exports it: each <code>⟹</code> becomes <code>STTfa.imp</code>, each variable an argument of type <code>STTfa.El STTfa.prop</code>, and the theorem a <code>thm</code> whose type is <code>STTfa.Prf</code> of the statement.")
note_3 = '<p class="tnote">followed by <code>:= …</code>, the proof term (' + str(proof_body_len) + ' characters), which <code>kocheck</code> and the guest type-check</p>'
row_dk = trow("c-dk", "Dedukti export", "examples/demo/ZK_Demo_Demo.dk", "private", r3_html, note_3, href=L_DEMO_THM)
step_3 = tstep("<b>Kontroli inside RISC Zero</b> checks the files and commits the statement in canonical form (arguments folded into <code>-&gt;</code>, every application in parentheses).")
journal_body = esc("theorem:   ZK_Demo_Demo.imp_distrib\nstatement: ") + r4_html
row_journal = trow("c-zk", "Receipt journal", "zk/receipts/imp_distrib.journal.json", "public", journal_body, href=L_JOURNAL_STMT)
step_4 = tstep("<b>zk/verifier</b> checks the receipt and translates: <code>STTfa.El STTfa.prop</code> to <code>Prop</code>, <code>STTfa.Prf P</code> to <code>P</code>, <code>STTfa.imp</code> to <code>→</code>, and drops the <code>__var</code> suffix.")
note_5 = '<p class="tnote"><code>lake build</code> regenerates this file from the receipt and fails if it differs by one byte</p>'
row_lean = trow("c-lean", "Lean axiom", "lean/ZkIsabelle/Imported.lean", "public", r5_html, note_5, href=L_AXIOM)
step_5 = tstep("Lean uses it like any theorem; <code>#print axioms</code> shows where it came from.")
note_6 = '<p class="tnote"><code>' + esc("'contraction' depends on axioms: [isa_ZK_Demo_imp_distrib]") + '</code></p>'
row_use = trow("c-lean", "Used in Lean", "lean/ZkIsabelle/Demo.lean", "public", esc(contraction), note_6, href=L_CONTRACTION)
trace_rows = "\n".join([row_isa_src, step_1, row_isa_thm, step_2, row_dk, step_3, row_journal, step_4, row_lean, step_5, row_use])

trace_html = f"""<section aria-labelledby="trace" class="sec">
  <h2 id="trace">One statement, end to end</h2>
  <p>The lemma is distribution of implication over itself, stated in Isabelle/Pure: <code class="nowrap">(A ⟹ B ⟹ C) ⟹ (A ⟹ B) ⟹ A ⟹ C</code>. Here it is in each form it takes. The colours mark the same part in every row:</p>
  <div class="legend"><span class="p1">A ⟹ B ⟹ C</span><span class="p2">A ⟹ B</span><span class="p3">A</span><span class="pc">C</span></div>
  <div class="trace">
{trace_rows}
  </div>
</section>"""

# ------------------------------------------------- what else the receipt pins

prf_names = ", ".join(d["name"].split(".", 1)[1] for d in prf_decls)
short = lambda h: h[:12] + "…"
files_list = "<br>".join("<code>" + esc(short(f["sha256"])) + "</code> " + esc(f["name"]) for f in journal["files"])
n_prf, n_rules, n_decls = len(prf_decls), len(journal["rules"]), len(journal["declarations"])
pins_html = f"""<section aria-labelledby="pins" class="sec">
  <h2 id="pins">What else the receipt pins</h2>
  <p>The statement alone is not enough: Dedukti accepts any declared constant of type <code>Prf P</code> as if proved, so a private file could simply declare the theorem. The journal therefore also lists everything the check rested on, and the verifier compares it with a reviewed policy.</p>
  <div class="pins">
    <div class="pin"><span class="pinhead">Checked files</span><span class="pintext">{files_list}</span><span class="pinnote">The prelude and Pure are pinned by hash. The demo file stays private.</span><span class="pinsrc">{link("zk/policy/pure.json", L_POLICY_FILES)}</span></div>
    <div class="pin"><span class="pinhead">Unproved declarations and rules</span><span class="pintext">{n_prf} Pure axioms: {esc(prf_names)}. {n_rules} rewrite rules, all in <code>STTfa.dk</code>.</span><span class="pinnote">{n_decls} declarations without a body in all. The demo file adds none.</span><span class="pinsrc">{link("zk/policy/pure.json", L_POLICY_DECLS)}</span></div>
    <div class="pin"><span class="pinhead">Guest program</span><span class="pintext">image ID <code>{esc(short(image_id))}</code></span><span class="pinnote">The receipt is valid only for this exact Kontroli guest.</span><span class="pinsrc">{link("guest", L_GUEST)} · {link("checker", L_CHECKER)} · {link("image-id.txt", L_IMAGE_ID)}</span></div>
  </div>
</section>"""

# ------------------------------------------------- what makes it fail

def has(items, key):
    hits = [i for i in items if key in i]
    if not hits:
        raise SystemExit(f"no captured output contains {key!r}")
    return True

has(rejections, "claim digest does not match")
has(rejections, "proof is invalid")
has(rejections, "is about ZK_Demo_Demo.imp_distrib")
has(rejections, "not in the policy: Pure.equal_elim")
has(binding_cases, "is not the text generated from the receipt")
has(binding_cases, "the receipt file is not a receipt")
def chk(path, marker):
    return link(path, src(path, marker))
fail_rows = [
    ("Isabelle", "the proof replaced by <code>sorry</code>", "build fails: depends on an oracle", chk("isabelle/check.sh", "expect_failure ZK_Demo_Sorry")),
    ("Isabelle", "built with <code>record_proofs = 0</code>", "build fails: no recorded proof term", chk("isabelle/check.sh", "expect_failure ZK_Demo_NoRec")),
    ("Dedukti", "one variable in the proof changed (<code>H</code> to <code>Ha</code>)", "<code>kocheck</code>: <code>Typing(Unconvertible)</code>", chk("examples/export-demo.sh", 'if check "$tmp/broken"')),
    ("zkVM", "the same broken file", "guest panics; no receipt", chk("zk/execute.sh", 'broken/ZK_Demo_Demo.dk" 2> broken.log')),
    ("Verifier", "a wrong image ID", "claim digest does not match", chk("zk/verify.sh", 'expect_reject "a wrong image ID"')),
    ("Verifier", "one byte of the receipt changed", "proof is invalid", chk("zk/verify.sh", 'expect_reject "a corrupted receipt"')),
    ("Verifier", "a policy without <code>Pure.equal_elim</code>", "declaration not in the policy", chk("zk/verify.sh", 'expect_reject "a policy without Pure.equal_elim"')),
    ("Lean", "one character of the axiom (<code>A → C</code> to <code>B → C</code>)", "<code>lake build</code> fails: not the text generated from the receipt", chk("lean/check-binding.sh", 'expect_build_failure "one character of the axiom changed"')),
    ("Lean", "the receipt truncated", "<code>lake build</code> fails: not a receipt", chk("lean/check-binding.sh", 'expect_build_failure "a truncated receipt"')),
]
if any("proof_208" in c for c in binding_cases):
    fail_rows.append(("Lean", "a valid receipt for another theorem", "<code>lake build</code> fails: the receipt is about <code>proof_208</code>", chk("lean/check-binding.sh", 'expect_build_failure "a valid receipt for another theorem"')))
fail_rows_html = "".join("<tr><td>" + a + "</td><td>" + b + "</td><td>" + c + "</td><td class=\"chk\">" + d + "</td></tr>" for a, b, c, d in fail_rows)
fails_html = f"""<section aria-labelledby="fails" class="sec">
  <h2 id="fails">What makes it fail</h2>
  <div class="tablewrap"><table class="fails">
    <thead><tr><th>Stage</th><th>Change</th><th>Result</th><th>Check</th></tr></thead>
    <tbody>{fail_rows_html}</tbody>
  </table></div>
</section>"""

page = f"""<title>zk-isabelle Walkthrough</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans+Condensed:wght@500;600&family=IBM+Plex+Sans:ital,wght@0,400;0,500;0,600;1,400&display=swap">
<style>
/* Layout: one reading column; the pipeline strip on top, then one section per
   artifact, joined by the command that turns one artifact into the next. */
:root {{
  --bg: #f4f6f6;
  --surface: #ffffff;
  --code-bg: #eef2f2;
  --fg: #172221;
  --muted: #586866;
  --line: #d3dcdb;
  --accent: #0e6f68;
  --isa: #9b3f7f;
  --dk: #0e6f68;
  --zk: #a86512;
  --lean: #2457c5;
  --ok: #17803d;
  --bad: #b42323;
  --mark: #fde9a8;
  --p1: #9a4a06; --p1-bg: #fcebd5; --p2: #0b5f94; --p2-bg: #dcecf8;
  --p3: #6b2bb0; --p3-bg: #ece2fa; --pc: #a3173a; --pc-bg: #fae1e8;
  --font-body: "IBM Plex Sans", system-ui, -apple-system, "Segoe UI", sans-serif;
  --font-head: "IBM Plex Sans Condensed", "IBM Plex Sans", system-ui, sans-serif;
  --font-mono: "IBM Plex Mono", ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace;
}}
@media (prefers-color-scheme: dark) {{
  :root:not([data-theme="light"]) {{
    --bg: #0f1615; --surface: #151e1d; --code-bg: #1a2524; --fg: #e2ebea;
    --muted: #93a5a3; --line: #2a3735; --accent: #3cc7b8; --isa: #e07fc2;
    --dk: #3cc7b8; --zk: #e6a14a; --lean: #7aa5ff; --ok: #4ccb78; --bad: #f07070;
    --mark: #5a4a12; color-scheme: dark;
    --p1: #f5b36b; --p1-bg: #3a2810; --p2: #7cc4f2; --p2-bg: #0f2c40;
    --p3: #c9a3f7; --p3-bg: #2c1d45; --pc: #f590a9; --pc-bg: #43172a;
  }}
}}
:root[data-theme="dark"] {{
  --bg: #0f1615; --surface: #151e1d; --code-bg: #1a2524; --fg: #e2ebea;
  --muted: #93a5a3; --line: #2a3735; --accent: #3cc7b8; --isa: #e07fc2;
  --dk: #3cc7b8; --zk: #e6a14a; --lean: #7aa5ff; --ok: #4ccb78; --bad: #f07070;
  --mark: #5a4a12; color-scheme: dark;
  --p1: #f5b36b; --p1-bg: #3a2810; --p2: #7cc4f2; --p2-bg: #0f2c40;
  --p3: #c9a3f7; --p3-bg: #2c1d45; --pc: #f590a9; --pc-bg: #43172a;
}}
* {{ box-sizing: border-box; }}
body {{
  background: var(--bg); color: var(--fg);
  font-family: var(--font-body); font-size: 15.5px; line-height: 1.6;
  padding-left: max(16px, env(safe-area-inset-left, 0px));
  padding-right: max(16px, env(safe-area-inset-right, 0px));
  padding-block: 32px 64px;
}}
.wrap {{ max-width: 980px; margin: 0 auto; display: flex; flex-direction: column; gap: 40px; }}
h1, h2, h3 {{ font-family: var(--font-head); text-wrap: balance; line-height: 1.2; margin: 0; }}
h1 {{ font-size: 2.1rem; font-weight: 600; letter-spacing: -0.01em; }}
h2 {{ font-size: 1.45rem; font-weight: 600; }}
h3 {{ font-size: 1.12rem; font-weight: 600; }}
p {{ margin: 0; max-width: 68ch; }}
a {{ color: var(--accent); }}
a:focus-visible, summary:focus-visible {{ outline: 2px solid var(--accent); outline-offset: 2px; }}
code, pre {{ font-family: var(--font-mono); }}
p code, li code, td code {{ font-size: 0.88em; background: var(--code-bg); padding: 0.05em 0.3em; border-radius: 3px; overflow-wrap: anywhere; }}
.eyebrow {{ font-family: var(--font-mono); font-size: 0.78rem; letter-spacing: 0.08em; text-transform: uppercase; color: var(--muted); }}
header {{ display: flex; flex-direction: column; gap: 12px; }}
header .lede {{ font-size: 1.08rem; color: var(--fg); }}
header .meta {{ color: var(--muted); font-size: 0.9rem; }}

/* pipeline strip */
.pipeline {{ display: flex; flex-wrap: wrap; align-items: stretch; gap: 8px; }}
.stage {{ flex: 1 1 150px; min-width: 0; background: var(--surface); border: 1px solid var(--line); border-top: 3px solid var(--c); border-radius: 6px; padding: 12px 14px; display: flex; flex-direction: column; gap: 4px; }}
.stage .name {{ font-family: var(--font-head); font-weight: 600; font-size: 1.02rem; color: var(--c); }}
.stage .what {{ font-size: 0.88rem; color: var(--fg); }}
.stage .vis {{ margin-top: auto; padding-top: 6px; font-family: var(--font-mono); font-size: 0.72rem; letter-spacing: 0.04em; text-transform: uppercase; color: var(--muted); }}
.arrow {{ align-self: center; color: var(--muted); font-size: 1.1rem; flex: 0 0 auto; }}
.c-isa {{ --c: var(--isa); }} .c-dk {{ --c: var(--dk); }} .c-zk {{ --c: var(--zk); }} .c-lean {{ --c: var(--lean); }}
.flow-note {{ color: var(--muted); font-size: 0.92rem; }}
@media (max-width: 720px) {{ .pipeline {{ flex-direction: column; }} .arrow {{ transform: rotate(90deg); }} }}

.facts {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 1px; background: var(--line); border: 1px solid var(--line); border-radius: 6px; overflow: hidden; }}
.fact {{ background: var(--surface); padding: 12px 14px; display: flex; flex-direction: column; gap: 2px; }}
.fact .num {{ font-family: var(--font-head); font-size: 1.4rem; font-weight: 600; font-variant-numeric: tabular-nums; }}
.fact .lbl {{ font-size: 0.82rem; color: var(--muted); }}

/* walkthrough */
.sec {{ display: flex; flex-direction: column; gap: 14px; }}
.nowrap {{ white-space: nowrap; }}
.legend {{ display: flex; flex-wrap: wrap; gap: 8px; font-family: var(--font-mono); font-size: 0.85rem; }}
.legend span {{ padding: 2px 10px; border-radius: 4px; }}
.p1 {{ color: var(--p1); background: var(--p1-bg); border-radius: 3px; }}
.p2 {{ color: var(--p2); background: var(--p2-bg); border-radius: 3px; }}
.p3 {{ color: var(--p3); background: var(--p3-bg); border-radius: 3px; }}
.pc {{ color: var(--pc); background: var(--pc-bg); border-radius: 3px; }}
.trace {{ display: flex; flex-direction: column; }}
.trow {{ display: grid; grid-template-columns: 190px minmax(0, 1fr); gap: 4px 16px; background: var(--surface); border: 1px solid var(--line); border-left: 3px solid var(--c); border-radius: 6px; padding: 10px 12px; }}
.tlabel {{ display: flex; flex-direction: column; gap: 2px; min-width: 0; }}
.tstage {{ font-family: var(--font-head); font-weight: 600; color: var(--c); }}
.twhere {{ font-family: var(--font-mono); font-size: 0.74rem; color: var(--muted); overflow-wrap: anywhere; }}
.tvis {{ font-family: var(--font-mono); font-size: 0.68rem; letter-spacing: 0.06em; text-transform: uppercase; color: var(--muted); }}
.tcode {{ min-width: 0; display: flex; flex-direction: column; gap: 6px; }}
.tcode pre.code {{ border-radius: 4px; font-size: 0.82rem; }}
.tnote {{ font-size: 0.82rem; color: var(--muted); max-width: none; }}
.tnote code {{ overflow-wrap: anywhere; }}
.tstep {{ font-size: 0.86rem; color: var(--muted); padding: 8px 0 8px 22px; border-left: 2px dashed var(--line); margin-left: 18px; }}
.tstep b {{ color: var(--fg); font-weight: 600; }}
.pins {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 12px; }}
.pin {{ background: var(--surface); border: 1px solid var(--line); border-radius: 6px; padding: 12px 14px; display: flex; flex-direction: column; gap: 6px; min-width: 0; }}
.pinhead {{ font-family: var(--font-head); font-weight: 600; }}
.pintext {{ font-size: 0.86rem; overflow-wrap: anywhere; }}
.pinnote {{ font-size: 0.8rem; color: var(--muted); margin-top: auto; }}
table.fails td:first-child {{ font-family: var(--font-mono); font-size: 0.78rem; color: var(--muted); white-space: nowrap; }}
.walk {{ display: flex; flex-direction: column; gap: 8px; }}
details.stepd {{ background: var(--surface); border: 1px solid var(--line); border-left: 3px solid var(--c); border-radius: 6px; }}
details.stepd > summary {{ list-style: none; cursor: pointer; display: grid; grid-template-columns: 32px minmax(0, 1fr) auto; gap: 12px; align-items: center; padding: 10px 14px; }}
details.stepd > summary::-webkit-details-marker {{ display: none; }}
details.stepd > summary::after {{ content: "+"; font-family: var(--font-mono); font-size: 1.1rem; color: var(--muted); }}
details.stepd[open] > summary::after {{ content: "−"; }}
details.stepd[open] > summary {{ border-bottom: 1px solid var(--line); }}
.badge {{ width: 30px; height: 30px; border-radius: 50%; border: 2px solid var(--c); color: var(--c); display: grid; place-items: center; font-family: var(--font-head); font-weight: 600; font-size: 0.92rem; }}
.sumtext {{ display: flex; flex-direction: column; gap: 1px; min-width: 0; }}
.sumtitle {{ font-family: var(--font-head); font-weight: 600; font-size: 1.02rem; }}
.sumline {{ font-size: 0.84rem; color: var(--muted); }}
.body {{ display: flex; flex-direction: column; gap: 14px; padding: 14px; min-width: 0; }}
.body .stagelabel {{ color: var(--c); }}
.transform {{ font-family: var(--font-mono); font-size: 0.82rem; color: var(--muted); border-left: 2px dashed var(--line); padding: 4px 0 4px 12px; margin-left: -1px; overflow-wrap: anywhere; }}
.transform b {{ color: var(--fg); font-weight: 500; }}

.panel {{ margin: 0; background: var(--surface); border: 1px solid var(--line); border-radius: 6px; overflow: hidden; min-width: 0; }}
.panel figcaption {{ display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 10px; padding: 7px 12px; border-bottom: 1px solid var(--line); font-size: 0.82rem; }}
.fname {{ font-family: var(--font-mono); font-weight: 500; }}
a.fname {{ color: var(--fg); text-decoration: none; border-bottom: 1px dotted var(--muted); }}
a.fname:hover {{ color: var(--accent); border-bottom-color: var(--accent); }}
.lines {{ color: var(--muted); font-weight: 400; font-size: 0.92em; }}
.twhere a {{ color: inherit; }}
.pinsrc {{ font-family: var(--font-mono); font-size: 0.74rem; }}
.srcnote {{ font-size: 0.82rem; color: var(--muted); }}
.srcnote a, .pinsrc a, td.chk a {{ font-family: var(--font-mono); font-size: 0.78rem; }}
td.chk {{ white-space: nowrap; }}
.note {{ color: var(--muted); }}
.tag {{ margin-left: auto; font-family: var(--font-mono); font-size: 0.7rem; letter-spacing: 0.06em; text-transform: uppercase; color: var(--muted); border: 1px solid var(--line); border-radius: 3px; padding: 0 6px; }}
pre.code {{ margin: 0; padding: 12px 14px; background: var(--code-bg); overflow-x: auto; font-size: 0.8rem; line-height: 1.55; tab-size: 2; }}
pre.code.wrap {{ white-space: pre-wrap; overflow-wrap: anywhere; }}
mark {{ background: var(--mark); color: inherit; border-radius: 2px; padding: 0 1px; }}
.pair {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 12px; }}
.pair > * {{ min-width: 0; }}

.result {{ display: flex; flex-wrap: wrap; align-items: baseline; gap: 6px 10px; font-size: 0.85rem; }}
.result code {{ font-size: 0.8rem; overflow-wrap: anywhere; min-width: 0; }}
.pill {{ font-family: var(--font-mono); font-size: 0.7rem; letter-spacing: 0.06em; text-transform: uppercase; padding: 1px 8px; border-radius: 999px; border: 1px solid currentColor; flex: 0 0 auto; }}
.result.ok .pill {{ color: var(--ok); }}
.result.bad .pill {{ color: var(--bad); }}

table {{ border-collapse: collapse; width: 100%; font-size: 0.86rem; }}
.tablewrap {{ overflow-x: auto; background: var(--surface); border: 1px solid var(--line); border-radius: 6px; }}
th, td {{ text-align: left; vertical-align: top; padding: 7px 12px; border-bottom: 1px solid var(--line); }}
tr:last-child td {{ border-bottom: 0; }}
th {{ font-family: var(--font-mono); font-size: 0.72rem; letter-spacing: 0.06em; text-transform: uppercase; color: var(--muted); font-weight: 500; }}
td.num {{ font-variant-numeric: tabular-nums; white-space: nowrap; }}

details {{ background: var(--surface); border: 1px solid var(--line); border-radius: 6px; }}
details > summary {{ cursor: pointer; padding: 8px 12px; font-size: 0.86rem; }}
details > pre.code {{ border-top: 1px solid var(--line); }}

.trust ol {{ margin: 0; padding-left: 1.3em; display: flex; flex-direction: column; gap: 8px; max-width: 72ch; }}
footer {{ color: var(--muted); font-size: 0.85rem; border-top: 1px solid var(--line); padding-top: 16px; }}
@media (max-width: 560px) {{
  .trow {{ grid-template-columns: minmax(0, 1fr); }}
  .tstep {{ margin-left: 8px; padding-left: 14px; }}
  h1 {{ font-size: 1.7rem; }}
}}
@media (prefers-reduced-motion: reduce) {{ * {{ scroll-behavior: auto; }} }}
</style>

<div class="wrap">

<header>
  <span class="eyebrow">Beneficial AI Foundation · Secure Stack · prototype</span>
  <h1>zk-isabelle walkthrough</h1>
  <p class="lede">An Isabelle proof is checked inside a zero-knowledge virtual machine, and Lean uses the theorem as an axiom backed by the resulting receipt, without ever re-checking the proof. This page follows one lemma through every file the pipeline produces.</p>
  <p class="meta">Built and measured on 2026-11-19 · repository <a href="https://github.com/Beneficial-AI-Foundation/zk-isabelle">Beneficial-AI-Foundation/zk-isabelle</a> at <a href="{REPO_URL}/tree/{SHA}"><code>{esc(SHA[:7])}</code></a> · file links point to that commit (the repository is private)</p>
</header>

<section aria-labelledby="how">
  <div style="display:flex;flex-direction:column;gap:14px">
    <h2 id="how">How it works</h2>
    <div class="pipeline">
      <div class="stage c-isa"><span class="name">Isabelle</span><span class="what">Build the theory with full proof terms recorded.</span><span class="vis">.thy → proof terms</span></div>
      <span class="arrow" aria-hidden="true">→</span>
      <div class="stage c-dk"><span class="name">Dedukti</span><span class="what">Export the proofs as λΠ-terms; check them natively.</span><span class="vis">.dk files · private</span></div>
      <span class="arrow" aria-hidden="true">→</span>
      <div class="stage c-zk"><span class="name">zkVM guest</span><span class="what">Kontroli type-checks every file inside RISC Zero.</span><span class="vis">journal · public</span></div>
      <span class="arrow" aria-hidden="true">→</span>
      <div class="stage c-zk"><span class="name">Receipt</span><span class="what">A succinct proof that this guest ran and output this journal.</span><span class="vis">bound to image ID</span></div>
      <span class="arrow" aria-hidden="true">→</span>
      <div class="stage c-lean"><span class="name">Lean</span><span class="what">The build verifies the receipt; the statement becomes an axiom.</span><span class="vis">axiom · public</span></div>
    </div>
    <p class="flow-note">The proof files stay private. What becomes public is the journal: the hash of every checked file, the theorem's statement, and every unproved declaration and rewrite rule the check relied on. Lean trusts the statement only because the build verifies the receipt and regenerates the axiom text from it.</p>
    <div class="facts">{facts_html}</div>
  </div>
</section>

{trace_html}

{pins_html}

{fails_html}

<section aria-labelledby="walk" class="sec">
  <h2 id="walk">Every file, step by step</h2>
  <p>The full files and tool outputs behind each row above. Open a step to see them.</p>

  <div class="walk">

  <article class="step c-isa">
    <div class="rail"><span class="badge">1</span></div>
    <div class="body">
      <span class="eyebrow stagelabel">Isabelle · isabelle/</span>
      <h3>The theory, built with proof terms recorded</h3>
      <p>A session whose parent is Pure, built with the options <code>isabelle_dedukti</code> needs. <code>record_proofs = 2</code> keeps the full proof term instead of only the result.</p>
      {panel("isabelle/ROOT", href=L_ROOT, body=code(root_session, marks=["record_proofs = 2"]), tag="session")}
      {panel("isabelle/Demo.thy", href=L_THY, body=code(thy_lemma, marks=["lemma imp_distrib"]), tag="theory", note="symbols as Isabelle displays them")}
      <p>An ML block after the lemma fails the build if the lemma rests on an oracle (which is how <code>sorry</code> appears) or if any node of its derivation lacks a recorded proof term. It prints what Isabelle recorded:</p>
      {panel("isabelle build_log -T ZK_Demo.Demo ZK_Demo", extra=[("printed by the ML block in isabelle/Demo.thy", L_ML)], body=code(buildlog_text, cls="wrap", marks=["H ∙ Hb ∙ (Ha ∙ Hb)"]), tag="build log")}
      {result(True, "builds", "ZK_Demo: no oracle, every derivation node has a recorded proof term")}
      {result(False, "fails", "copy with sorry (quick_and_dirty): imp_distrib depends on an oracle")}
      {result(False, "fails", "copy with record_proofs = 0: imp_distrib has derivation nodes without recorded proof terms")}
      <div class="transform">→ <b>isabelle dedukti_generate -k -D out Pure</b> and <b>… ZK_Demo</b>, then <b>examples/normalise.sh</b></div>
    </div>
  </article>

  <article class="step c-dk">
    <div class="rail"><span class="badge">2</span></div>
    <div class="body">
      <span class="eyebrow stagelabel">Dedukti · examples/</span>
      <h3>The export: Isabelle's logic and proofs as λΠ-terms</h3>
      <p><code>STTfa.dk</code> is the prelude that encodes Isabelle's logic: types, propositions, <code>imp</code> for ⟹, <code>all</code> for ⋀, and <code>Prf P</code>, the type of proofs of <code>P</code>. Its three rewrite rules say that a proof of an implication is a function on proofs.</p>
      {panel("examples/pure/STTfa.dk", href=L_STTFA, body=code(sttfa, marks=["def Prf : El prop -> Type."]), tag="prelude", note=f"{len(sttfa.encode()) + 1} bytes")}
      <p><code>Pure.dk</code> holds Pure's constants, its eight axioms as declarations without a body, and 123 theorems, each a <code>thm</code> whose proof body the checker type-checks.</p>
      {panel("examples/pure/Pure.dk", href=L_PURE_AX, extra=X_PROTECT, body=code(pure_excerpt, cls="wrap", marks=["equal_elim :", "thm protectD"]), tag="Pure", note=f"{len((repo / 'examples/pure/Pure.dk').read_bytes()):,} bytes")}
      <p>The lemma arrives as a theorem with its proof term. The proof leans on Pure's unnamed theorems <code>Pure.proof_14</code> and <code>Pure.proof_20</code> and on three intermediate theorems of the Isar proof.</p>
      {panel("examples/demo/ZK_Demo_Demo.dk", href=L_DEMO_THM, body=code(wrap_dk(imp_line), marks=["thm imp_distrib"]), tag="private", note=f"{len(demo.encode()):,} bytes, 4 theorems, no axioms")}
      <p>The exporter writes for <code>dkcheck</code>. <code>kocheck</code> needs two textual changes: no <code>#REQUIRE</code> lines, and no module prefix on a module's own names.</p>
      <div class="pair">
        {panel("raw Pure.dk (exporter output, not committed)", extra=X_NORMALISE, body=code(raw_text, cls="wrap", marks=["#REQUIRE STTfa.", "Pure.eq"]), tag="exporter")}
        {panel("examples/pure/Pure.dk", href=L_PURE_HEAD, extra=X_EQ_ELIM, body=code(norm_text, cls="wrap", marks=["(eq STTfa.prop"]), tag="checked")}
      </div>
      <p>One finding along the way: on a proof that uses <code>sorry</code>, the exporter crashes inside, exits with status 0 and leaves the theorem out. So every later stage checks that the target theorem is really there.</p>
      <div class="transform">→ <b>kocheck STTfa.dk Pure.dk ZK_Demo_Demo.dk</b></div>
    </div>
  </article>

  <article class="step c-dk">
    <div class="rail"><span class="badge">3</span></div>
    <div class="body">
      <span class="eyebrow stagelabel">Dedukti · native check</span>
      <h3>Checked natively with kocheck, and a broken copy rejected</h3>
      <p>Before any zero-knowledge machinery, the native checker accepts the three files. The broken fixture changes one variable in the proof of <code>imp_distrib</code>, passing a proof of <code>A ⟹ B</code> where a proof of <code>A ⟹ B ⟹ C</code> is needed.</p>
      <div class="pair">
        {panel("examples/demo/ZK_Demo_Demo.dk", href=L_DEMO_THM, note="end of the proof", body=code(proof_part, cls="wrap", marks=[" H__var)."]), tag="accepted")}
        {panel("examples/demo/broken/ZK_Demo_Demo.dk", href=L_BROKEN_THM, note="end of the proof", body=code(broken_part, cls="wrap", marks=[" Ha__var)."]), tag="rejected")}
      </div>
      {result(True, "accepted", "kocheck STTfa.dk Pure.dk ZK_Demo_Demo.dk  (exit 0)")}
      {result(False, "rejected", "broken copy: " + kocheck_broken + "  (exit 1)")}
      <p><code>kocheck</code> also warns three times that the rewrite rules of <code>STTfa.dk</code> carry no type annotations. It adds such rules without checking them, so the prelude stays on the trusted side.</p>
      <div class="transform">→ <b>zk/host execute</b> (RISC Zero executor) and <b>zk/host prove</b> (real proof)</div>
    </div>
  </article>

  <article class="step c-zk">
    <div class="rail"><span class="badge">4</span></div>
    <div class="body">
      <span class="eyebrow stagelabel">zkVM guest · zk/</span>
      <h3>Kontroli inside RISC Zero: private files in, public journal out</h3>
      <p>The guest is the <code>kontroli</code> 0.4.0 library behind <code>kocheck</code>, running sequentially inside RISC Zero 3.1.0. It reads the three files as private input, hashes each one, checks every command exactly as <code>kocheck</code> does, and panics on any failure. If it finishes, it commits the journal below. Dedukti accepts any declared constant of type <code>Prf P</code> as if proved, so the journal lists every declaration without a body and every rewrite rule. Without those lists, a private file could simply declare the theorem.</p>
      {panel("zk/receipts/imp_distrib.journal.json", href=L_JOURNAL, note="declarations shortened", body=code(journal_text, cls="wrap", marks=['"theorem": "ZK_Demo_Demo.imp_distrib"']), tag="public")}
      <div class="tablewrap"><table>
        <thead><tr><th>Run</th><th>Result</th></tr></thead>
        <tbody>
          <tr><td>Execute mode, Pure + demo</td><td class="num">{fmt_int(execute_cycles)} user cycles · 33 segments · {esc(execute_time)}</td></tr>
          <tr><td>Execute mode, Pure alone</td><td class="num">27,236,641 user cycles (the demo adds about 1 M)</td></tr>
          <tr><td>Execute mode, broken copy</td><td><code>{esc(execute_broken)}</code></td></tr>
          <tr><td>Real proving, succinct receipt</td><td class="num">{stats['proving_seconds']:,.1f} s · {fmt_int(stats['total_cycles'])} total cycles · 24-core CPU, no GPU</td></tr>
        </tbody>
      </table></div>
      <div class="transform">→ <b>zk/verifier</b> with the image ID, the policy and the expected theorem</div>
    </div>
  </article>

  <article class="step c-zk">
    <div class="rail"><span class="badge">5</span></div>
    <div class="body">
      <span class="eyebrow stagelabel">Receipt and verifier · zk/receipts/, zk/policy/</span>
      <h3>The receipt, and what the verifier checks</h3>
      <p>The receipt proves that the guest with image ID <code>{esc(image_id)}</code> halted successfully and committed exactly this journal. It is {fmt_int(stats['receipt_bytes'])} bytes; the journal inside it is {fmt_int(stats['journal_bytes'])} bytes. The verifier accepts it only if all of the following hold:</p>
      <ul style="margin:0;padding-left:1.2em;max-width:68ch;display:flex;flex-direction:column;gap:4px">
        <li>The receipt verifies against the pinned image ID. Dev-mode receipts are always rejected.</li>
        <li>The first files are <code>STTfa.dk</code> and <code>Pure.dk</code> with the hashes pinned in <code>zk/policy/pure.json</code>.</li>
        <li>The declarations and rewrite rules equal the policy's lists exactly: {len(policy['declarations'])} declarations and {len(policy['rules'])} rules, all from the prelude and Pure. The private file adds none.</li>
        <li>The journal names the expected theorem.</li>
      </ul>
      {panel("zk/verify.sh", href=L_VERIFY, note="output", body=code(verify_accept, cls="wrap", marks=["ACCEPTED"]), tag="accepted")}
      <div class="tablewrap"><table>
        <thead><tr><th>Tampered input</th><th>Verifier says</th></tr></thead>
        <tbody>{reject_rows(rejections)}</tbody>
      </table></div>
      <div class="transform">→ <b>verifier --lean-file ZkIsabelle/Imported.lean --write</b> (once), then the Lake build</div>
    </div>
  </article>

  <article class="step c-lean">
    <div class="rail"><span class="badge">6</span></div>
    <div class="body">
      <span class="eyebrow stagelabel">Lean · lean/</span>
      <h3>The statement translated, and the axiom it becomes</h3>
      <p>The verifier translates the Dedukti statement in the journal with a fixed mapping for the Pure fragment. Anything outside it is rejected, not guessed.</p>
      <div class="tablewrap"><table>
        <thead><tr><th>Dedukti (STTfa)</th><th>Isabelle</th><th>Lean</th></tr></thead>
        <tbody>
          <tr><td><code>x : STTfa.El STTfa.prop -&gt; T</code></td><td>a proposition variable</td><td><code>∀ (x : Prop), T</code></td></tr>
          <tr><td><code>STTfa.Prf P</code></td><td>a proof of <code>P</code></td><td><code>P</code></td></tr>
          <tr><td><code>STTfa.imp P Q</code></td><td><code>P ⟹ Q</code></td><td><code>P → Q</code></td></tr>
          <tr><td><code>STTfa.all a (x =&gt; P)</code></td><td><code>⋀x. P</code></td><td><code>∀ (x : a), P</code></td></tr>
          <tr><td><code>A__var</code></td><td><code>?A</code></td><td><code>A</code></td></tr>
        </tbody>
      </table></div>
      <p class="srcnote">Mapping implemented in {link("zk/verifier/src/lean.rs", L_MAPPING)}</p>
      {panel("lean/ZkIsabelle/Imported.lean", href=L_IMPORTED, body=code(imported, cls="wrap", marks=["axiom isa_ZK_Demo_imp_distrib : ∀ (A B C : Prop), (A → B → C) → (A → B) → A → C"]), tag="generated")}
      <div class="transform">→ <b>lake build</b>, which runs the <b>receiptCheck</b> target first</div>
    </div>
  </article>

  <article class="step c-lean">
    <div class="rail"><span class="badge">7</span></div>
    <div class="body">
      <span class="eyebrow stagelabel">Lean · lean/lakefile.lean</span>
      <h3>The binding: lake build checks the receipt</h3>
      <p>The library needs a custom Lake target that runs the verifier on the committed receipt and regenerates <code>Imported.lean</code> from its journal. If the file on disk differs by a single byte, the build stops. The header holds the receipt's SHA-256, so even a different valid receipt fails.</p>
      {panel("lean/lakefile.lean", href=L_LAKE, body=code(lake_target, marks=["needs := #[receiptCheck]"]), tag="Lake")}
      <div class="tablewrap"><table>
        <thead><tr><th>Change</th><th>lake build fails with</th></tr></thead>
        <tbody>{reject_rows(binding_cases)}</tbody>
      </table></div>
      <div class="transform">→ corollaries in <b>ZkIsabelle/Demo.lean</b></div>
    </div>
  </article>

  <article class="step c-lean">
    <div class="rail"><span class="badge">8</span></div>
    <div class="body">
      <span class="eyebrow stagelabel">Lean · lean/ZkIsabelle/Demo.lean</span>
      <h3>Using the theorem in Lean</h3>
      <p>Corollaries use the axiom like any other theorem. <code>#print axioms</code> shows it as the only dependency beyond Lean's three standard axioms, and <code>#guard_msgs</code> turns those lists into build checks.</p>
      {panel("lean/ZkIsabelle/Demo.lean", href=L_DEMO_LEAN, body=code(demo_lean_body, marks=["isa_ZK_Demo_imp_distrib, propext, Classical.choice, Quot.sound"]), tag="Lean")}
      {result(True, "builds", "'contraction' depends on axioms: [isa_ZK_Demo_imp_distrib]")}
      {result(True, "builds", "'cases_on' depends on axioms: [isa_ZK_Demo_imp_distrib, propext, Classical.choice, Quot.sound]")}
    </div>
  </article>

  </div>
</section>

<section class="trust" aria-labelledby="trust" style="display:flex;flex-direction:column;gap:12px">
  <h2 id="trust">What still has to be trusted</h2>
  <p>Kontroli rechecks every proof, so Isabelle's kernel and the exporter's translation of proofs drop out. What fixes the meaning of the checked statement stays trusted:</p>
  <ol>
    <li><b>The Dedukti encoding of Pure.</b> <code>STTfa.dk</code> and <code>Pure.dk</code> fix what the constants and axioms mean. They are pinned by hash, and their 30 declarations and 3 rewrite rules are listed in a reviewed policy.</li>
    <li><b>How the exporter states the theorem.</b> The Dedukti type must mean the Isabelle statement. It is reviewed by hand, and the receipt commits to its canonical text.</li>
    <li><b>Kontroli and its parser.</b> They are mitigated by native <code>kocheck</code> runs and broken fixtures that must fail.</li>
    <li><b>RISC Zero and its verifier.</b> They are pinned to one guest image ID. That ID is not yet reproducible across machines, because the guest is not built with RISC Zero's Docker build.</li>
    <li><b>The Dedukti-to-Lean translation.</b> It is a short, fixed mapping in <code>zk/verifier/src/lean.rs</code>, and the Lake build fails if the axiom drifts from its output.</li>
  </ol>
</section>

<footer>
  Tools: Isabelle2025 · isabelle_dedukti 925d138 · kocheck 0.4.2 / kontroli 0.4.0 · RISC Zero 3.1.0 · Lean 4.28.0. Every code panel above is copied from the repository or from a tool's output on 2026-11-19.
</footer>

</div>
"""

import re as _re
_lines = {
    "1": "Session on Pure, built with full proof terms; sorry and missing proof terms fail the build.",
    "2": "STTfa.dk prelude, Pure.dk, and the lemma as a thm with its proof; normalised for kocheck.",
    "3": "kocheck accepts the files and rejects the broken proof.",
    "4": "The guest checks the files in RISC Zero and commits the journal; 28.2 M cycles.",
    "5": "232 KB succinct receipt; the verifier accepts it and rejects tampered inputs.",
    "6": "The fixed Dedukti-to-Lean mapping and the generated Imported.lean.",
    "7": "The Lake target that verifies the receipt, and what makes the build fail.",
    "8": "Corollaries and their #print axioms.",
}
def _collapse(m):
    c, n, eyebrow, title, inner = m.groups()
    return (f'<details class="stepd {c}"><summary><span class="badge">{n}</span>'
            f'<span class="sumtext"><span class="eyebrow stagelabel">{eyebrow}</span>'
            f'<span class="sumtitle">{title}</span><span class="sumline">{esc(_lines[n])}</span></span></summary>'
            f'<div class="body">{inner}</div></details>')
page, _n = _re.subn(
    r'<article class="step (c-\w+)">\s*<div class="rail"><span class="badge">(\d)</span></div>\s*<div class="body">\s*'
    r'<span class="eyebrow stagelabel">(.*?)</span>\s*<h3>(.*?)</h3>(.*?)</div>\s*</article>',
    _collapse, page, flags=_re.S)
assert _n == 8, _n

out.write_text(page)
print(f"wrote {out} ({len(page.encode()):,} bytes)")
