//! Translate a canonical Dedukti statement (as printed by `zk-checker`) of
//! the Pure fragment into a Lean proposition.
//!
//! The mapping, for the encoding in `STTfa.dk`:
//!
//! | Dedukti | Lean |
//! | --- | --- |
//! | `x : STTfa.Set -> T` | `∀ (x : Type), T` |
//! | `STTfa.El STTfa.prop` | `Prop` |
//! | `STTfa.El a` | `a` |
//! | `STTfa.El (STTfa.arr a b)` | `a → b` |
//! | `x : S -> T` | `∀ (x : S), T` |
//! | `S -> T` | `S → T` |
//! | `STTfa.Prf P` | `P` |
//! | `STTfa.imp P Q` (Isabelle `⟹`) | `P → Q` |
//! | `STTfa.all a (x : S => P)` (Isabelle `⋀`) | `∀ (x : a), P` |
//!
//! Variable names lose the `__var` suffix the exporter adds. Anything else
//! (other constants, applications of variables, Pure's equality) is
//! rejected, because the prototype has no reviewed translation for it.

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
        let la = to_lean_type(a, ctx)?;
        return match x {
            Some(x) => {
                if kind == Kind::Proof {
                    // A named proof hypothesis that is never used reads as an implication.
                    return Err(format!("named proof hypothesis {} is not supported", x));
                }
                let name = lean_name(x)?;
                ctx.push((x.clone(), kind));
                let lb = to_lean_type(b, ctx);
                ctx.pop();
                Ok(Lean::Forall(name, Box::new(la), Box::new(lb?)))
            }
            None => Ok(Lean::Arrow(Box::new(la), Box::new(to_lean_type(b, ctx)?))),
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
        let name = lean_name(x)?;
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
/// merged, as in `∀ (A B C : Prop), ...`.
fn print(t: &Lean) -> String {
    match t {
        Lean::Prop => "Prop".into(),
        Lean::Type => "Type".into(),
        Lean::Var(x) => x.clone(),
        Lean::Arrow(a, b) => {
            let left = match **a {
                Lean::Arrow(..) | Lean::Forall(..) => format!("({})", print(a)),
                _ => print(a),
            };
            format!("{} → {}", left, print(b))
        }
        Lean::Forall(..) => {
            let mut groups: Vec<(Vec<String>, String)> = Vec::new();
            let mut body = t;
            while let Lean::Forall(x, ty, rest) = body {
                let ty = print(ty);
                match groups.last_mut() {
                    Some((names, last)) if *last == ty => names.push(x.clone()),
                    _ => groups.push((vec![x.clone()], ty)),
                }
                body = rest;
            }
            let binders: Vec<String> = groups
                .iter()
                .map(|(names, ty)| format!("({} : {})", names.join(" "), ty))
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
}
