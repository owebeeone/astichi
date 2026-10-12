//! Ordered suite splices move existing nodes without changing their identities.
use std::collections::{BTreeMap, BTreeSet};

use pyo3::prelude::*;
use pyo3::types::{PyAny, PyInt, PyString, PyTuple};
use rustpython_ast::fold::{self, Fold, Foldable};
use rustpython_ast::Visitor;
use rustpython_parser::ast::{self, Ranged};
use rustpython_parser::text_size::TextRange;

pub(super) struct SuiteSplice {
    parent: u32,
    field: String,
    expected: Vec<u32>,
    replacement: Vec<u32>,
}

pub(super) fn validated_rows(py: Python<'_>, rows: &Bound<'_, PyAny>) -> PyResult<Vec<SuiteSplice>> {
    if !rows.get_type().is(&py.get_type::<PyTuple>()) {
        return Err(crate::errors::schema_error("statement plan requires an exact tuple"));
    }
    let rows = rows.cast::<PyTuple>()?;
    if rows.len() > super::NODE_LIMIT {
        return Err(crate::errors::schema_error("native statement action budget exceeds 100000"));
    }
    let mut total_references = 0;
    for (index, row) in rows.iter().enumerate() {
        if !row.get_type().is(&py.get_type::<PyTuple>()) || row.len()? != 4 {
            return Err(crate::errors::schema_error(&format!("statement plan rows[{index}] requires four exact fields")));
        }
        if !row.get_item(0)?.get_type().is(&py.get_type::<PyInt>()) || !row.get_item(1)?.get_type().is(&py.get_type::<PyString>()) {
            return Err(crate::errors::schema_error("statement plan parent/field has invalid exact scalar type"));
        }
        for field in 2..4 {
            let references = row.get_item(field)?;
            if !references.get_type().is(&py.get_type::<PyTuple>()) {
                return Err(crate::errors::schema_error("statement references must be an exact tuple"));
            }
            let references = references.cast::<PyTuple>()?;
            total_references += references.len();
            if total_references > super::NODE_LIMIT {
                return Err(crate::errors::schema_error("native statement reference budget exceeds 100000"));
            }
            for value in references.iter() {
                if !value.get_type().is(&py.get_type::<PyInt>()) {
                    return Err(crate::errors::schema_error("statement references require exact integer identities"));
                }
            }
        }
    }
    let mut result = Vec::new();
    let mut seen = BTreeSet::new();
    for row in rows.iter() {
        let parent = row.get_item(0)?.extract::<u32>()?;
        let field = row.get_item(1)?.extract::<String>()?;
        if !seen.insert((parent, field.clone())) {
            return Err(crate::errors::schema_error("duplicate statement-suite plan"));
        }
        let references = |index: usize| -> PyResult<Vec<u32>> {
            row.get_item(index)?.cast::<PyTuple>()?.iter().map(|value| value.extract::<u32>()).collect()
        };
        result.push(SuiteSplice { parent, field, expected: references(2)?, replacement: references(3)? });
    }
    Ok(result)
}

#[derive(Default)]
struct StatementIndex {
    statements: BTreeMap<u32, ast::Stmt>,
}
impl Visitor for StatementIndex {
    fn visit_stmt(&mut self, node: ast::Stmt) {
        self.statements.insert(node.range().start().to_u32(), node.clone());
        self.generic_visit_stmt(node);
    }
}

struct SuiteFolder<'a> {
    rows: &'a [SuiteSplice],
    lookup: BTreeMap<(u32, String), usize>,
    statements: BTreeMap<u32, ast::Stmt>,
    found: BTreeSet<usize>,
    count: usize,
    seen_nodes: BTreeSet<u32>,
}
impl SuiteFolder<'_> {
    fn suite(&mut self, range: TextRange, field: &str, body: &mut Vec<ast::Stmt>) -> PyResult<()> {
        if let Some(&index) = self.lookup.get(&(range.start().to_u32(), field.to_string())) {
            let row = &self.rows[index];
            let current: Vec<u32> = body.iter().map(|node| node.range().start().to_u32()).collect();
            if current != row.expected {
                return Err(crate::errors::schema_error("statement plan old suite does not match"));
            }
            *body = row.replacement.iter().map(|key| self.statements.get(key).cloned()
                .ok_or_else(|| crate::errors::schema_error("statement plan references missing source node"))).collect::<PyResult<_>>()?;
            self.found.insert(index);
        }
        Ok(())
    }
}
impl Fold<TextRange> for SuiteFolder<'_> {
    type TargetU = TextRange;
    type Error = PyErr;
    type UserContext = ();
    fn will_map_user(&mut self, _user: &TextRange) {}
    fn map_user(&mut self, range: TextRange, _context: ()) -> PyResult<TextRange> {
        self.count += 1;
        if self.count > super::NODE_LIMIT {
            return Err(crate::errors::schema_error("expanded native node budget exceeds 100000"));
        }
        if !self.seen_nodes.insert(range.start().to_u32()) {
            return Err(crate::errors::schema_error("statement movement would alias a native node identity"));
        }
        Ok(range)
    }
    fn fold_mod_module(&mut self, mut node: ast::ModModule) -> PyResult<ast::ModModule> {
        self.suite(node.range, "body", &mut node.body)?;
        fold::fold_mod_module(self, node)
    }
    fn fold_stmt(&mut self, mut node: ast::Stmt) -> PyResult<ast::Stmt> {
        match &mut node {
            ast::Stmt::FunctionDef(data) => { self.suite(data.range, "body", &mut data.body)?; }
            ast::Stmt::AsyncFunctionDef(data) => { self.suite(data.range, "body", &mut data.body)?; }
            ast::Stmt::ClassDef(data) => { self.suite(data.range, "body", &mut data.body)?; }
            ast::Stmt::For(data) => {
                self.suite(data.range, "body", &mut data.body)?;
                self.suite(data.range, "orelse", &mut data.orelse)?;
            }
            ast::Stmt::AsyncFor(data) => {
                self.suite(data.range, "body", &mut data.body)?;
                self.suite(data.range, "orelse", &mut data.orelse)?;
            }
            ast::Stmt::While(data) => {
                self.suite(data.range, "body", &mut data.body)?;
                self.suite(data.range, "orelse", &mut data.orelse)?;
            }
            ast::Stmt::If(data) => {
                self.suite(data.range, "body", &mut data.body)?;
                self.suite(data.range, "orelse", &mut data.orelse)?;
            }
            ast::Stmt::With(data) => { self.suite(data.range, "body", &mut data.body)?; }
            ast::Stmt::AsyncWith(data) => { self.suite(data.range, "body", &mut data.body)?; }
            ast::Stmt::Try(data) => {
                self.suite(data.range, "body", &mut data.body)?;
                self.suite(data.range, "orelse", &mut data.orelse)?;
                self.suite(data.range, "finalbody", &mut data.finalbody)?;
            }
            ast::Stmt::TryStar(data) => {
                self.suite(data.range, "body", &mut data.body)?;
                self.suite(data.range, "orelse", &mut data.orelse)?;
                self.suite(data.range, "finalbody", &mut data.finalbody)?;
            }
            _ => {}
        }
        fold::fold_stmt(self, node)
    }
    fn fold_except_handler_except_handler(&mut self, mut node: ast::ExceptHandlerExceptHandler) -> PyResult<ast::ExceptHandlerExceptHandler> {
        self.suite(node.range, "body", &mut node.body)?;
        fold::fold_except_handler_except_handler(self, node)
    }
    fn fold_match_case(&mut self, mut node: ast::MatchCase) -> PyResult<ast::MatchCase> {
        self.suite(node.range, "body", &mut node.body)?;
        fold::fold_match_case(self, node)
    }
}

pub(super) fn apply(module: ast::ModModule, rows: &[SuiteSplice]) -> PyResult<(ast::ModModule, usize)> {
    let mut index = StatementIndex::default();
    for statement in &module.body { index.visit_stmt(statement.clone()); }
    let mut folder = SuiteFolder { rows, lookup: rows.iter().enumerate()
        .map(|(index, row)| ((row.parent, row.field.clone()), index)).collect(),
        statements: index.statements, found: BTreeSet::new(), count: 0, seen_nodes: BTreeSet::new() };
    let changed = module.fold(&mut folder)?;
    if folder.found.len() != rows.len() {
        return Err(crate::errors::schema_error("statement plan references missing parent/field"));
    }
    Ok((changed, folder.count))
}
