//! Check Dedukti files with the Kontroli library and compute the public
//! output (the [`Journal`]).
//!
//! This follows `kocheck` 0.4.2 run without `-j` and `-c`: every file is
//! wrapped in a module named after the file, its commands are parsed one by
//! one, every introduced constant is type-checked (including the body of a
//! definition or theorem), and every rewrite rule is added to the global
//! context. As in `kocheck`, a rewrite rule is type-checked only if all its
//! pattern variables carry a type annotation, and it is added either way.
//! This is why the journal lists every rewrite rule.
//!
//! The code is used both natively (by the host, to compare with the zkVM
//! run) and inside the RISC Zero guest.

use kontroli::kernel::{self, GCtx};
use kontroli::parse::term::{AppH, Atom};
use kontroli::parse::{Intro, Lazy, Scoped, Symb, Term};
use kontroli::share::Command as SharedCommand;
use kontroli::{symbol, Share, Symbol, Symbols};
use zk_core::{Declaration, FileDigest, GuestInput, Journal, RewriteRule};

/// A parsed term whose variables are de Bruijn indices.
type PTerm = Term<Atom<Symb<String>>, String>;

/// Check the input files and return the public output, or a message that
/// says why checking failed.
///
/// `sha256` computes the SHA-256 hash of a file. The guest passes the
/// accelerated RISC Zero implementation.
pub fn check(input: &GuestInput, sha256: impl Fn(&[u8]) -> [u8; 32]) -> Result<Journal, String> {
    let mut syms: Symbols<'static> = Symbols::new();
    let mut gc: GCtx<'static> = GCtx::new();
    gc.eta = input.eta;

    let mut files = Vec::new();
    let mut declarations = Vec::new();
    let mut rules = Vec::new();
    let mut statement = None;

    for file in &input.files {
        let module = module_name(&file.name)?;
        files.push(FileDigest {
            name: file.name.clone(),
            sha256: to_hex(&sha256(file.content.as_bytes())),
        });
        syms.set_path(vec![module.clone()]);

        let lines = file.content.lines().map(String::from);
        for (index, cmd) in Lazy::new(lines).enumerate() {
            let cmd: Scoped<String> =
                cmd.map_err(|e| format!("{}: command {}: parse error: {:?}", file.name, index, e))?;
            let at = |what: &str| format!("{}: command {}: {}", file.name, index, what);

            match &cmd {
                Scoped::Intro(name, args, intro) => {
                    let qualified = format!("{}.{}", module, name);
                    match intro {
                        Intro::Declaration(ty) | Intro::Definition(Some(ty), None) => {
                            declarations.push(Declaration {
                                name: qualified.clone(),
                                statement: print_statement(&module, args, ty).map_err(|e| at(&e))?,
                            });
                        }
                        Intro::Theorem(ty, _) if qualified == input.theorem => {
                            statement = Some(print_statement(&module, args, ty).map_err(|e| at(&e))?);
                        }
                        _ => {}
                    }
                }
                Scoped::Rules(rs) => {
                    for rule in rs {
                        rules.push(RewriteRule {
                            module: module.clone(),
                            text: print_rule(&module, rule).map_err(|e| at(&e))?,
                            type_checked: rule.ctx.iter().all(|(_, ty)| ty.is_some()),
                        });
                    }
                }
            }

            let cmd = share(cmd, &mut syms).map_err(|e| at(&format!("{:?}", e)))?;
            infer_check(cmd, &mut gc).map_err(|e| at(&format!("{:?}", e)))?;
        }
    }

    let statement = statement.ok_or_else(|| format!("theorem {} not found", input.theorem))?;
    Ok(Journal {
        files,
        eta: input.eta,
        theorem: input.theorem.clone(),
        statement,
        declarations,
        rules,
    })
}

/// The module name of a file: its name without `.dk`. Only plain names are
/// accepted, so every module sits directly under the root and an unqualified
/// symbol in module `M` always means `M.symbol`.
fn module_name(file_name: &str) -> Result<String, String> {
    let stem = file_name
        .strip_suffix(".dk")
        .ok_or_else(|| format!("{}: file name must end in .dk", file_name))?;
    let plain = !stem.is_empty()
        && stem.chars().all(|c| c.is_ascii_alphanumeric() || c == '_')
        && !stem.starts_with(|c: char| c.is_ascii_digit());
    if plain {
        Ok(stem.to_string())
    } else {
        Err(format!("{}: module name must be a plain identifier", file_name))
    }
}

/// Turn a parsed command into a shared one, introducing its symbol, as
/// `kocheck` does. Symbols live for the whole run, so they are leaked.
fn share(
    cmd: Scoped<String>,
    syms: &mut Symbols<'static>,
) -> Result<kontroli::Command<Symbol<'static>, kontroli::share::Intro<'static>, kontroli::share::Rule<'static>>, kontroli::Error>
{
    match cmd.share(syms)? {
        SharedCommand::Intro(id, it) => {
            let owned: &'static symbol::Owned = Box::leak(Box::new(symbol::Owned::new(id.clone())));
            let id = syms.insert(id, owned)?;
            Ok(kontroli::Command::Intro(id, it))
        }
        SharedCommand::Rules(rules) => Ok(kontroli::Command::Rules(rules)),
    }
}

/// Infer and check one command, as `kocheck` does without `-j`.
fn infer_check(
    cmd: kontroli::Command<Symbol<'static>, kontroli::share::Intro<'static>, kontroli::share::Rule<'static>>,
    gc: &mut GCtx<'static>,
) -> Result<(), kontroli::Error> {
    match cmd {
        kontroli::Command::Intro(sym, it) => {
            let rewritable = it.rewritable();
            let (typing, check) = kernel::intro(it, gc)?;
            if let Some(check) = check {
                check.check(gc)?;
            }
            gc.insert(sym, typing, rewritable)?;
        }
        kontroli::Command::Rules(rules) => {
            for rule in rules.iter().cloned() {
                let rule = rule.map_lhs(kontroli::Pattern::from);
                if let Ok(rule) = kontroli::Rule::try_from(rule) {
                    kernel::rewrite(rule, gc)?.check(gc)?;
                }
            }
            rules.into_iter().try_for_each(|r| gc.add_rule(r))?;
        }
    }
    Ok(())
}

/// Print the type of a constant introduced with arguments `args` and type
/// `ty`, as the product over the arguments.
fn print_statement(module: &str, args: &[(String, PTerm)], ty: &PTerm) -> Result<String, String> {
    let mut out = String::new();
    let mut binders = Vec::new();
    for (x, aty) in args {
        out.push('(');
        out.push_str(x);
        out.push_str(" : ");
        print_term(module, aty, &mut binders, &mut out)?;
        out.push_str(" -> ");
        binders.push(Some(x.clone()));
    }
    print_term(module, ty, &mut binders, &mut out)?;
    out.extend(args.iter().map(|_| ')'));
    Ok(out)
}

/// Print a rewrite rule as `[x, y : T] lhs --> rhs`.
fn print_rule(module: &str, rule: &kontroli::parse::Rule<String, PTerm>) -> Result<String, String> {
    let mut out = String::from("[");
    let mut binders = Vec::new();
    for (i, (x, ty)) in rule.ctx.iter().enumerate() {
        if i > 0 {
            out.push_str(", ");
        }
        out.push_str(x);
        if let Some(ty) = ty {
            out.push_str(" : ");
            print_term(module, ty, &mut binders, &mut out)?;
        }
        binders.push(Some(x.clone()));
    }
    out.push_str("] ");
    print_term(module, &rule.lhs, &mut binders, &mut out)?;
    out.push_str(" --> ");
    print_term(module, &rule.rhs, &mut binders, &mut out)?;
    Ok(out)
}

/// Print a term in canonical form: every application in parentheses, every
/// binder in parentheses, constants fully qualified, and bound variables by
/// name. `binders` holds the enclosing binders, innermost last; `None` stands
/// for the anonymous binder of a non-dependent product `A -> B`.
fn print_term(module: &str, t: &PTerm, binders: &mut Vec<Option<String>>, out: &mut String) -> Result<(), String> {
    if t.args.is_empty() {
        return print_head(module, &t.head, binders, out);
    }
    out.push('(');
    print_head(module, &t.head, binders, out)?;
    for arg in &t.args {
        out.push(' ');
        print_term(module, arg, binders, out)?;
    }
    out.push(')');
    Ok(())
}

fn print_head(
    module: &str,
    h: &AppH<Atom<Symb<String>>, String>,
    binders: &mut Vec<Option<String>>,
    out: &mut String,
) -> Result<(), String> {
    match h {
        AppH::Atom(Atom::Const(s)) => {
            if s.path.is_empty() {
                out.push_str(module);
                out.push('.');
            }
            out.push_str(&s.to_string());
        }
        AppH::Atom(Atom::Var(i)) => out.push_str(&var_name(binders, *i)?),
        AppH::Atom(Atom::Type) => out.push_str("Type"),
        AppH::Abst(x, ty, tm) => {
            out.push('(');
            out.push_str(x);
            if let Some(ty) = ty {
                out.push_str(" : ");
                print_term(module, ty, binders, out)?;
            }
            out.push_str(" => ");
            binders.push(Some(x.clone()));
            print_term(module, tm, binders, out)?;
            binders.pop();
            out.push(')');
        }
        AppH::Prod(x, ty, tm) => {
            out.push('(');
            if let Some(x) = x {
                out.push_str(x);
                out.push_str(" : ");
            }
            print_term(module, ty, binders, out)?;
            out.push_str(" -> ");
            binders.push(x.clone());
            print_term(module, tm, binders, out)?;
            binders.pop();
            out.push(')');
        }
    }
    Ok(())
}

/// The name of de Bruijn variable `i`. Fails if the binder is anonymous or
/// if an inner binder has the same name, because the printed name would
/// then refer to the wrong binder.
fn var_name(binders: &[Option<String>], i: usize) -> Result<String, String> {
    let pos = binders
        .len()
        .checked_sub(i + 1)
        .ok_or_else(|| format!("unbound variable {}", i))?;
    let name = binders[pos]
        .clone()
        .ok_or_else(|| format!("variable {} refers to an anonymous binder", i))?;
    if binders[pos + 1..].iter().any(|b| b.as_deref() == Some(name.as_str())) {
        return Err(format!("variable {} is shadowed by an inner binder", name));
    }
    Ok(name)
}

fn to_hex(bytes: &[u8]) -> String {
    bytes.iter().map(|b| format!("{:02x}", b)).collect()
}
