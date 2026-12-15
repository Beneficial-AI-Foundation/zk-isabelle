//! Translate a canonical Dedukti statement (as printed by `zk-checker`) of
//! the Pure fragment into a Lean proposition.
//!
//! The mapping, for the encoding in `STTfa.dk`:
//!
//! | Dedukti | Lean |
//! | --- | --- |
//! | `x : STTfa.Set -> T` | `∀ (x : Type) [Nonempty x], T` |
//! | `STTfa.El STTfa.prop` | `Prop` |
//! | `STTfa.El a` | `a` |
//! | `STTfa.El (STTfa.arr a b)` | `a → b` |
//! | `x : S -> T` | `∀ (x : S), T` |
//! | `S -> T` | `S → T` |
//! | `STTfa.Prf P` | `P` |
//! | `STTfa.imp P Q` (Isabelle `⟹`) | `P → Q` |
//! | `STTfa.all a (x : S => P)` (Isabelle `⋀`) | `∀ (x : a), P` |
//!
//! A type variable carries `[Nonempty x]` because Isabelle types are never
//! empty and the encoding relies on it (`Pure.dummy_pattern` is a term of
//! every type); without it a checked theorem can become a Lean axiom that
//! proves `False`. A type binder without a name is rejected, since the
//! instance needs the name. The rows for `x : S -> T` and `S -> T` apply
//! when `S` is not `STTfa.Set`.
//!
//! Variable names lose the `__var` suffix the exporter adds. A binder whose
//! Lean name is already the Lean name of a variable in scope (`P__var`
//! inside `P`) is rejected, since it would capture the outer variable and
//! change the statement. Anything else
//! (other constants, applications of variables, Pure's equality, a named
//! proof premise `h : STTfa.Prf P -> T`) is rejected, because the
//! prototype has no reviewed translation for it.
//!
//! The rules, the reasons for them and the rules planned for HOL are
//! recorded in `docs/EMBEDDING_DECISIONS.md`. A change to this table
//! changes that file and a unit test below in the same commit.

use std::fmt;

/// A parsed canonical Dedukti term.
#[derive(Clone, Debug, PartialEq)]
enum Dk {
    Const(String),
    Var(String),
    App(Box<Dk>, Vec<Dk>),
    Prod(Option<String>, Box<Dk>, Box<Dk>),
    Abst(String, Option<Box<Dk>>, Box<Dk>),
}

/// A Lean term of the fragment we produce.
#[derive(Clone, Debug, PartialEq)]
enum Lean {
    Prop,
    Type,
    Var(String),
    Arrow(Box<Lean>, Box<Lean>),
    Forall(String, Box<Lean>, Box<Lean>),
    /// `∀ (x : Type) [Nonempty x], body`: a type variable, non-empty as in
    /// Isabelle.
    ForallType(String, Box<Lean>),
}

/// Translate a canonical Dedukti statement into the text of a Lean
/// proposition.
pub fn statement_to_lean(statement: &str) -> Result<String, String> {
    let tokens = tokenize(statement)?;
    let mut pos = 0;
    let term = parse_term(&tokens, &mut pos)?;
    if pos != tokens.len() {
        return Err(format!("unexpected text after the statement at token {}", pos));
    }
    let lean = to_lean_type(&term, &mut Vec::new())?;
    Ok(print(&lean))
}

// ---------------------------------------------------------------- parsing

#[derive(Clone, Debug, PartialEq)]
enum Tok {
    LPar,
    RPar,
    Arrow,
    FatArrow,
    Colon,
    Ident(String),
}

fn tokenize(s: &str) -> Result<Vec<Tok>, String> {
    let mut out = Vec::new();
    let mut chars = s.char_indices().peekable();
    while let Some((i, c)) = chars.next() {
        match c {
            ' ' => {}
            '(' => out.push(Tok::LPar),
            ')' => out.push(Tok::RPar),
            ':' => out.push(Tok::Colon),
            '-' if s[i..].starts_with("->") => {
                chars.next();
                out.push(Tok::Arrow);
            }
            '=' if s[i..].starts_with("=>") => {
                chars.next();
                out.push(Tok::FatArrow);
            }
            c if c.is_ascii_alphanumeric() || c == '_' => {
                let mut ident = c.to_string();
                while let Some(&(_, d)) = chars.peek() {
                    if d.is_ascii_alphanumeric() || d == '_' || d == '.' || d == '\'' {
                        ident.push(d);
                        chars.next();
                    } else {
                        break;
                    }
                }
                out.push(Tok::Ident(ident));
            }
            _ => return Err(format!("unexpected character {:?} at {}", c, i)),
        }
    }
    Ok(out)
}

/// The canonical form puts every compound term in parentheses, so a term is
/// either an identifier or a parenthesised group.
fn parse_term(toks: &[Tok], pos: &mut usize) -> Result<Dk, String> {
    match toks.get(*pos) {
        Some(Tok::Ident(x)) => {
            *pos += 1;
            // Constants are qualified (they contain a dot); variables are not.
            Ok(if x.contains('.') { Dk::Const(x.clone()) } else { Dk::Var(x.clone()) })
        }
        Some(Tok::LPar) => {
            *pos += 1;
            let t = parse_group(toks, pos)?;
            expect(toks, pos, Tok::RPar)?;
            Ok(t)
        }
        other => Err(format!("expected a term at token {}, found {:?}", pos, other)),
    }
}

fn parse_group(toks: &[Tok], pos: &mut usize) -> Result<Dk, String> {
    // Binder: `x : T -> U` or `x : T => U`.
    if let (Some(Tok::Ident(x)), Some(Tok::Colon)) = (toks.get(*pos), toks.get(*pos + 1)) {
        let x = x.clone();
        *pos += 2;
        let ty = parse_term(toks, pos)?;
        return match toks.get(*pos) {
            Some(Tok::Arrow) => {
                *pos += 1;
                Ok(Dk::Prod(Some(x), Box::new(ty), Box::new(parse_term(toks, pos)?)))
            }
            Some(Tok::FatArrow) => {
                *pos += 1;
                Ok(Dk::Abst(x, Some(Box::new(ty)), Box::new(parse_term(toks, pos)?)))
            }
            other => Err(format!("expected -> or => at token {}, found {:?}", pos, other)),
        };
    }
    // Untyped abstraction: `x => U`.
    if let (Some(Tok::Ident(x)), Some(Tok::FatArrow)) = (toks.get(*pos), toks.get(*pos + 1)) {
        let x = x.clone();
        *pos += 2;
        return Ok(Dk::Abst(x, None, Box::new(parse_term(toks, pos)?)));
    }
    let head = parse_term(toks, pos)?;
    // Non-dependent product: `T -> U`.
    if toks.get(*pos) == Some(&Tok::Arrow) {
        *pos += 1;
        return Ok(Dk::Prod(None, Box::new(head), Box::new(parse_term(toks, pos)?)));
    }
    // Application: `f a b`.
    let mut args = Vec::new();
    while toks.get(*pos) != Some(&Tok::RPar) {
        args.push(parse_term(toks, pos)?);
    }
    if args.is_empty() {
        return Err(format!("empty application at token {}", pos));
    }
    Ok(Dk::App(Box::new(head), args))
}

fn expect(toks: &[Tok], pos: &mut usize, t: Tok) -> Result<(), String> {
    if toks.get(*pos) == Some(&t) {
        *pos += 1;
        Ok(())
    } else {
        Err(format!("expected {:?} at token {}, found {:?}", t, pos, toks.get(*pos)))
    }
}

// ------------------------------------------------------------ translation

/// What a bound Dedukti variable stands for.
#[derive(Clone, Copy, PartialEq)]
enum Kind {
    /// A type variable (`x : STTfa.Set`).
    Type,
    /// A term of some type, including propositions (`x : STTfa.El a`).
    Term,
    /// A proof (`x : STTfa.Prf P`); it cannot occur in a statement.
    Proof,
}

fn lean_name(x: &str) -> Result<String, String> {
    let base = x.strip_suffix("__var").unwrap_or(x);
    let valid = !base.is_empty()
        && base.chars().all(|c| c.is_ascii_alphanumeric() || c == '_')
        && !base.starts_with(|c: char| c.is_ascii_digit());
    if valid {
        Ok(base.to_string())
    } else {
        Err(format!("cannot name variable {} in Lean", x))
    }
}

/// The Lean name of a new binder `x`. It must differ from the Lean name of
/// every variable in scope: dropping `__var` can give two Dedukti variables
/// (`P` and `P__var`) one Lean name, and the inner binder would then capture
/// references to the outer one.
fn binder_name(x: &str, ctx: &[(String, Kind)]) -> Result<String, String> {
    let name = lean_name(x)?;
    if let Some((y, _)) = ctx.iter().find(|(y, _)| lean_name(y).as_deref() == Ok(name.as_str())) {
        return Err(format!("variables {} and {} would both be {} in Lean", y, x, name));
    }
    Ok(name)
}

fn app_of<'a>(t: &'a Dk, name: &str) -> Option<&'a [Dk]> {
    match t {
        Dk::App(head, args) if **head == Dk::Const(name.to_string()) => Some(args),
        _ => None,
    }
}

/// Translate a Dedukti type (something of sort `Type`) into a Lean type.
fn to_lean_type(t: &Dk, ctx: &mut Vec<(String, Kind)>) -> Result<Lean, String> {
    if *t == Dk::Const("STTfa.Set".into()) {
        return Ok(Lean::Type);
    }
    if let Some([a]) = app_of(t, "STTfa.El") {
        return to_lean_set(a, ctx);
    }
    if let Some([p]) = app_of(t, "STTfa.Prf") {
        return to_lean_prop(p, ctx);
    }
    if let Dk::Prod(x, a, b) = t {
        let kind = kind_of(a);
        return match x {
            Some(x) => {
                if kind == Kind::Proof {
                    // A named proof hypothesis that is never used reads as an implication.
                    return Err(format!("named proof hypothesis {} is not supported", x));
                }
                // A type binder has no Lean type to translate: it becomes
                // `(x : Type) [Nonempty x]`.
                let la = if kind == Kind::Type { None } else { Some(to_lean_type(a, ctx)?) };
                let name = binder_name(x, ctx)?;
                ctx.push((x.clone(), kind));
                let lb = to_lean_type(b, ctx);
                ctx.pop();
                let lb = Box::new(lb?);
                Ok(match la {
                    None => Lean::ForallType(name, lb),
                    Some(la) => Lean::Forall(name, Box::new(la), lb),
                })
            }
            None => {
                if kind == Kind::Type {
                    // `[Nonempty x]` needs a name for the type.
                    return Err("a type binder without a name is not supported".into());
                }
                let la = to_lean_type(a, ctx)?;
                Ok(Lean::Arrow(Box::new(la), Box::new(to_lean_type(b, ctx)?)))
            }
        };
    }
    Err(format!("no Lean translation for the type {:?}", t))
}

fn kind_of(ty: &Dk) -> Kind {
    if *ty == Dk::Const("STTfa.Set".into()) {
        Kind::Type
    } else if app_of(ty, "STTfa.Prf").is_some() {
        Kind::Proof
    } else {
        Kind::Term
    }
}

/// Translate an Isabelle type (a term of `STTfa.Set`) into a Lean type.
fn to_lean_set(a: &Dk, ctx: &mut Vec<(String, Kind)>) -> Result<Lean, String> {
    if *a == Dk::Const("STTfa.prop".into()) {
        return Ok(Lean::Prop);
    }
    if let Some([x, y]) = app_of(a, "STTfa.arr") {
        return Ok(Lean::Arrow(Box::new(to_lean_set(x, ctx)?), Box::new(to_lean_set(y, ctx)?)));
    }
    if let Dk::Var(x) = a {
        return var(x, Kind::Type, ctx);
    }
    Err(format!("no Lean translation for the Isabelle type {:?}", a))
}

/// Translate an Isabelle proposition (a term of `STTfa.El STTfa.prop`).
fn to_lean_prop(p: &Dk, ctx: &mut Vec<(String, Kind)>) -> Result<Lean, String> {
    if let Some([a, b]) = app_of(p, "STTfa.imp") {
        return Ok(Lean::Arrow(Box::new(to_lean_prop(a, ctx)?), Box::new(to_lean_prop(b, ctx)?)));
    }
    if let Some([ty, Dk::Abst(x, _, body)]) = app_of(p, "STTfa.all") {
        let lty = to_lean_set(ty, ctx)?;
        let name = binder_name(x, ctx)?;
        ctx.push((x.clone(), Kind::Term));
        let lbody = to_lean_prop(body, ctx);
        ctx.pop();
        return Ok(Lean::Forall(name, Box::new(lty), Box::new(lbody?)));
    }
    if let Dk::Var(x) = p {
        return var(x, Kind::Term, ctx);
    }
    Err(format!("no Lean translation for the proposition {:?}", p))
}

fn var(x: &str, want: Kind, ctx: &[(String, Kind)]) -> Result<Lean, String> {
    match ctx.iter().rev().find(|(y, _)| y == x) {
        Some((_, k)) if *k == want => Ok(Lean::Var(lean_name(x)?)),
        Some(_) => Err(format!("variable {} is used at the wrong kind", x)),
        None => Err(format!("unbound variable {}", x)),
    }
}

// ---------------------------------------------------------------- printing

/// Print with Lean's conventions: `→` is right-associative, `∀` extends as
/// far right as possible, and consecutive binders with the same type are
/// merged, as in `∀ (A B C : Prop), ...`. A type binder is printed as
/// `(x : Type) [Nonempty x]` and never merged.
fn print(t: &Lean) -> String {
    /// A group of binders: `(x y : T)`, or one type binder.
    enum Group {
        Vars(Vec<String>, String),
        Type(String),
    }
    match t {
        Lean::Prop => "Prop".into(),
        Lean::Type => "Type".into(),
        Lean::Var(x) => x.clone(),
        Lean::Arrow(a, b) => {
            let left = match **a {
                Lean::Arrow(..) | Lean::Forall(..) | Lean::ForallType(..) => format!("({})", print(a)),
                _ => print(a),
            };
            format!("{} → {}", left, print(b))
        }
        Lean::Forall(..) | Lean::ForallType(..) => {
            let mut groups: Vec<Group> = Vec::new();
            let mut body = t;
            loop {
                match body {
                    Lean::Forall(x, ty, rest) => {
                        let ty = print(ty);
                        match groups.last_mut() {
                            Some(Group::Vars(names, last)) if *last == ty => names.push(x.clone()),
                            _ => groups.push(Group::Vars(vec![x.clone()], ty)),
                        }
                        body = rest;
                    }
                    Lean::ForallType(x, rest) => {
                        groups.push(Group::Type(x.clone()));
                        body = rest;
                    }
                    _ => break,
                }
            }
            let binders: Vec<String> = groups
                .iter()
                .map(|g| match g {
                    Group::Vars(names, ty) => format!("({} : {})", names.join(" "), ty),
                    Group::Type(x) => format!("({} : Type) [Nonempty {}]", x, x),
                })
                .collect();
            format!("∀ {}, {}", binders.join(" "), print(body))
        }
    }
}

impl fmt::Display for Lean {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        f.write_str(&print(self))
    }
}

#[cfg(test)]
mod tests {
    use super::statement_to_lean;
    use std::collections::BTreeMap;

    /// A documentation check: the rows of the interpretation table in
    /// `docs/EMBEDDING_DECISIONS.md` marked `in lean.rs` are exactly the
    /// rows of the table in this file's doc comment (the same Dedukti and
    /// Lean forms, each Dedukti form once). It compares the two texts; the
    /// other tests check what the code does.
    #[test]
    fn doc_table_matches_record() {
        /// The cells of a table row, split on every `|` that is not escaped
        /// as `\|` (Markdown tables escape a `|` even inside code).
        fn cells(line: &str) -> Vec<String> {
            let body = line.trim();
            let body = body.strip_prefix('|').and_then(|b| b.strip_suffix('|')).unwrap_or(body);
            let (mut out, mut cur, mut chars) = (Vec::new(), String::new(), body.chars());
            while let Some(ch) = chars.next() {
                match ch {
                    '\\' => match chars.next() {
                        Some('|') => cur.push('|'),
                        Some(other) => {
                            cur.push('\\');
                            cur.push(other);
                        }
                        None => cur.push('\\'),
                    },
                    '|' => out.push(std::mem::take(&mut cur).trim().to_string()),
                    _ => cur.push(ch),
                }
            }
            out.push(cur.trim().to_string());
            out
        }
        fn is_separator(c: &[String]) -> bool {
            c.iter().all(|x| !x.is_empty() && x.chars().all(|ch| ch == '-' || ch == ':'))
        }
        /// The rows of the Markdown table whose header line is `header`: the
        /// contiguous lines after it, each a full row of the same width.
        fn table(text: &str, header: &str) -> (Vec<String>, Vec<Vec<String>>) {
            let mut lines = text.lines().skip_while(|l| l.trim() != header);
            let head = cells(lines.next().unwrap_or_else(|| panic!("no table with header {}", header)));
            let mut rows = Vec::new();
            for l in lines.take_while(|l| !l.trim().is_empty()) {
                assert!(l.trim().starts_with('|') && l.trim().ends_with('|'), "not a full table row: {}", l);
                let c = cells(l);
                assert_eq!(c.len(), head.len(), "row width differs from the header: {}", l);
                if !is_separator(&c) {
                    rows.push(c);
                }
            }
            (head, rows)
        }
        fn unique(pairs: Vec<(String, String)>, what: &str) -> BTreeMap<String, String> {
            let mut map = BTreeMap::new();
            for (k, v) in pairs {
                assert!(map.insert(k.clone(), v).is_none(), "{} lists {} twice", what, k);
            }
            map
        }
        // The doc-comment table, without its "(Isabelle `...`)" notes.
        let doc: String = include_str!("lean.rs")
            .lines()
            .take_while(|l| l.starts_with("//!"))
            .map(|l| l.trim_start_matches("//!").trim_start())
            .collect::<Vec<_>>()
            .join("\n");
        let (_, rows) = table(&doc, "| Dedukti | Lean |");
        let code = unique(
            rows.into_iter()
                .map(|c| {
                    let dk = c[0].find(" (Isabelle `").map_or(c[0].clone(), |i| c[0][..i].to_string());
                    (dk, c[1].clone())
                })
                .collect(),
            "the table in lean.rs",
        );
        // The record's interpretation table, rows marked `in lean.rs`.
        let record_text = include_str!("../../../docs/EMBEDDING_DECISIONS.md");
        let (head, rows) = table(
            record_text,
            "| Dedukti form | Isabelle | Lean form | Rule | Status | Trusted or proved | Alignment lemma |",
        );
        let col = |name: &str| head.iter().position(|h| h == name).unwrap_or_else(|| panic!("no column {}", name));
        let (dk, lean, status) = (col("Dedukti form"), col("Lean form"), col("Status"));
        let record = unique(
            rows.into_iter()
                .filter(|c| c[status] == "`in lean.rs`")
                .map(|c| (c[dk].clone(), c[lean].clone()))
                .collect(),
            "docs/EMBEDDING_DECISIONS.md",
        );
        assert!(!code.is_empty(), "no rows found in the doc-comment table of lean.rs");
        assert_eq!(
            code, record,
            "the table in lean.rs and the rows of docs/EMBEDDING_DECISIONS.md marked `in lean.rs` differ"
        );
    }

    #[test]
    fn nested_implications() {
        let dk = "(A__var : (STTfa.El STTfa.prop) -> (B__var : (STTfa.El STTfa.prop) -> \
                  (C__var : (STTfa.El STTfa.prop) -> (STTfa.Prf (STTfa.imp (STTfa.imp A__var \
                  (STTfa.imp B__var C__var)) (STTfa.imp (STTfa.imp A__var B__var) \
                  (STTfa.imp A__var C__var)))))))";
        assert_eq!(
            statement_to_lean(dk).unwrap(),
            "∀ (A B C : Prop), (A → B → C) → (A → B) → A → C"
        );
    }

    #[test]
    fn meta_forall_and_type_variables() {
        // ⋀x. P x ⟹ P x, with x of a type variable 'a, as Pure.dk writes it.
        let dk = "(_a__var : STTfa.Set -> (P__var : (STTfa.El (STTfa.arr _a__var STTfa.prop)) -> \
                  (STTfa.Prf (STTfa.all _a__var (x__var : (STTfa.El _a__var) => \
                  (STTfa.imp (P__var x__var) (P__var x__var)))))))";
        // Applications of variables are not in the supported fragment yet.
        assert!(statement_to_lean(dk).is_err());
    }

    #[test]
    fn rejects_unknown_constants() {
        let dk = "(A__var : (STTfa.El STTfa.prop) -> (STTfa.Prf (Pure.prop_const A__var)))";
        assert!(statement_to_lean(dk).is_err());
    }

    #[test]
    fn type_variables_are_nonempty() {
        // (⋀x::'a. PROP P) ⟹ PROP P, which checks in Dedukti with the proof
        // `h => h (Pure.dummy_pattern _a__var)`. Without `Nonempty`, the Lean
        // axiom would prove False at `Empty` (issue 6).
        let dk = "(_a__var : STTfa.Set -> (P__var : (STTfa.El STTfa.prop) -> \
                  (STTfa.Prf (STTfa.imp (STTfa.all _a__var (x__var : (STTfa.El _a__var) => P__var)) \
                  P__var))))";
        assert_eq!(
            statement_to_lean(dk).unwrap(),
            "∀ (_a : Type) [Nonempty _a] (P : Prop), (∀ (x : _a), P) → P"
        );
    }

    #[test]
    fn two_type_variables() {
        // Each type binder keeps its own instance; the two are not merged.
        let dk = "(_a__var : STTfa.Set -> (_b__var : STTfa.Set -> (P__var : (STTfa.El STTfa.prop) -> \
                  (STTfa.Prf (STTfa.imp (STTfa.all _a__var (x__var : (STTfa.El _a__var) => \
                  (STTfa.all _b__var (y__var : (STTfa.El _b__var) => P__var)))) P__var)))))";
        assert_eq!(
            statement_to_lean(dk).unwrap(),
            "∀ (_a : Type) [Nonempty _a] (_b : Type) [Nonempty _b] (P : Prop), \
             (∀ (x : _a) (y : _b), P) → P"
        );
    }

    #[test]
    fn function_types_and_premises() {
        // A variable of a function type and of a type variable, and an
        // unnamed premise.
        let dk = "(_a__var : STTfa.Set -> (f__var : (STTfa.El (STTfa.arr _a__var _a__var)) -> \
                  (x__var : (STTfa.El _a__var) -> (P__var : (STTfa.El STTfa.prop) -> \
                  ((STTfa.Prf P__var) -> (STTfa.Prf P__var))))))";
        assert_eq!(
            statement_to_lean(dk).unwrap(),
            "∀ (_a : Type) [Nonempty _a] (f : _a → _a) (x : _a) (P : Prop), P → P"
        );
    }

    #[test]
    fn premises_keep_their_order() {
        // P ⟹ Q ⟹ P with unnamed premises: reversing an arrow would give
        // the different statement (Q → P) → P.
        let dk = "(P__var : (STTfa.El STTfa.prop) -> (Q__var : (STTfa.El STTfa.prop) -> \
                  ((STTfa.Prf P__var) -> ((STTfa.Prf Q__var) -> (STTfa.Prf P__var)))))";
        assert_eq!(statement_to_lean(dk).unwrap(), "∀ (P Q : Prop), P → Q → P");
    }

    #[test]
    fn rejects_named_proof_premise() {
        let dk = "(P__var : (STTfa.El STTfa.prop) -> (h__var : (STTfa.Prf P__var) -> (STTfa.Prf P__var)))";
        assert!(statement_to_lean(dk).unwrap_err().contains("named proof hypothesis"));
    }

    #[test]
    fn rejects_name_capture() {
        // P ⟹ (⋀P__var::prop. P), a valid Pure theorem. Dropping `__var`
        // naively gives `∀ (P : Prop), P → ∀ (P : Prop), P`, which proves False.
        let dk = "(P : (STTfa.El STTfa.prop) -> (STTfa.Prf (STTfa.imp P \
                  (STTfa.all STTfa.prop (P__var : (STTfa.El STTfa.prop) => P)))))";
        assert!(statement_to_lean(dk).unwrap_err().contains("would both be P"));
        // The same with a type variable and a term variable.
        let dk = "(_a__var : STTfa.Set -> (_a : (STTfa.El STTfa.prop) -> (STTfa.Prf _a)))";
        assert!(statement_to_lean(dk).unwrap_err().contains("would both be _a"));
    }

    #[test]
    fn rejects_type_binder_without_a_name() {
        let dk = "(STTfa.Set -> (P__var : (STTfa.El STTfa.prop) -> (STTfa.Prf (STTfa.imp P__var P__var))))";
        assert!(statement_to_lean(dk).is_err());
    }
}
