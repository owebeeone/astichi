//! Exact lexical field rewrites, executed in Rust after read-only planning.
use std::collections::{BTreeMap, BTreeSet};

use pyo3::prelude::*;
use pyo3::types::{PyAny, PyInt, PyString, PyTuple};
use rustpython_ast::fold::{self, Fold, Foldable};
use rustpython_parser::ast;
use rustpython_parser::text_size::TextRange;

pub(super) struct Rewrite {
    node_id: u32,
    kind: String,
    field: String,
    expected: String,
    replacement: String,
}

pub(super) fn validated_rows(
    py: Python<'_>, rows: &Bound<'_, PyAny>, workspace_id: u64,
) -> PyResult<Vec<Rewrite>> {
    if !rows.get_type().is(&py.get_type::<PyTuple>()) {
        return Err(crate::errors::schema_error("name plan rows must be an exact tuple"));
    }
    let rows = rows.cast::<PyTuple>()?;
    if rows.len() > super::NODE_LIMIT {
        return Err(crate::errors::schema_error("native action budget exceeds 100000"));
    }
    // Inspect every scalar before extracting strings or traversing graph data;
    // exact builtin types cannot invoke arbitrary conversion hooks.
    let mut text_bytes = 0;
    for (index, row) in rows.iter().enumerate() {
        if !row.get_type().is(&py.get_type::<PyTuple>()) || row.len()? != 6 {
            return Err(crate::errors::schema_error(&format!("name plan rows[{index}] requires six exact fields")));
        }
        for field in 0..6 {
            let value = row.get_item(field)?;
            let valid = if field < 2 {
                value.get_type().is(&py.get_type::<PyInt>())
            } else {
                value.get_type().is(&py.get_type::<PyString>())
            };
            if !valid {
                return Err(crate::errors::schema_error(&format!("name plan rows[{index}][{field}] has invalid exact scalar type")));
            }
            if field >= 2 {
                text_bytes += value.extract::<String>()?.len();
                if text_bytes > 64 * 1024 * 1024 {
                    return Err(crate::errors::schema_error("native plan text budget exceeds 64 MiB"));
                }
            }
        }
    }
    let mut result = Vec::new();
    let mut seen = BTreeSet::new();
    for row in rows.iter() {
        if row.get_item(0)?.extract::<u64>()? != workspace_id {
            return Err(crate::errors::schema_error("node reference belongs to another workspace"));
        }
        let node_id = row.get_item(1)?.extract::<u32>()?;
        let kind = row.get_item(2)?.extract::<String>()?;
        let field = row.get_item(3)?.extract::<String>()?;
        if !seen.insert((node_id, field.clone())) {
            return Err(crate::errors::schema_error("duplicate native field rewrite"));
        }
        let replacement: String = row.get_item(5)?.extract()?;
        let dotted = (kind == "alias" && field == "name") || (kind == "ImportFrom" && field == "module");
        let wildcard = kind == "alias" && field == "name" && replacement == "*";
        if !wildcard {
            for segment in replacement.split('.') {
                let identifier = PyString::new(py, segment).call_method0("isidentifier")?.extract::<bool>()?;
                let keyword = py.import("keyword")?.getattr("iskeyword")?.call1((segment,))?.extract::<bool>()?;
                if !identifier || keyword || (!dotted && replacement.contains('.')) {
                    return Err(crate::errors::schema_error("name plan replacement is not a valid identifier/module spelling"));
                }
            }
        }
        result.push(Rewrite { node_id, kind, field, expected: row.get_item(4)?.extract()?, replacement });
    }
    Ok(result)
}

struct NameFolder<'a> {
    rows: &'a [Rewrite],
    lookup: BTreeMap<(u32, String), usize>,
    found: BTreeSet<usize>,
}

impl NameFolder<'_> {
    fn rewrite(&mut self, range: TextRange, kind: &str, field: &str, value: &mut ast::Identifier) -> PyResult<()> {
        if let Some(&index) = self.lookup.get(&(range.start().to_u32(), field.to_string())) {
            let row = &self.rows[index];
            if row.kind != kind || row.expected != value.as_str() {
                return Err(crate::errors::schema_error("native field rewrite expected node/old value mismatch"));
            }
            *value = ast::Identifier::new(row.replacement.clone());
            self.found.insert(index);
        }
        Ok(())
    }
}

impl Fold<TextRange> for NameFolder<'_> {
    type TargetU = TextRange;
    type Error = PyErr;
    type UserContext = ();
    fn will_map_user(&mut self, _user: &TextRange) {}
    fn map_user(&mut self, range: TextRange, _context: ()) -> PyResult<TextRange> { Ok(range) }

    fn fold_expr_name(&mut self, mut node: ast::ExprName) -> PyResult<ast::ExprName> {
        self.rewrite(node.range, "Name", "id", &mut node.id)?;
        fold::fold_expr_name(self, node)
    }
    fn fold_arg(&mut self, mut node: ast::Arg) -> PyResult<ast::Arg> {
        self.rewrite(node.range, "arg", "arg", &mut node.arg)?;
        fold::fold_arg(self, node)
    }
    fn fold_stmt_function_def(&mut self, mut node: ast::StmtFunctionDef) -> PyResult<ast::StmtFunctionDef> {
        self.rewrite(node.range, "FunctionDef", "name", &mut node.name)?;
        fold::fold_stmt_function_def(self, node)
    }
    fn fold_stmt_async_function_def(&mut self, mut node: ast::StmtAsyncFunctionDef) -> PyResult<ast::StmtAsyncFunctionDef> {
        self.rewrite(node.range, "AsyncFunctionDef", "name", &mut node.name)?;
        fold::fold_stmt_async_function_def(self, node)
    }
    fn fold_stmt_class_def(&mut self, mut node: ast::StmtClassDef) -> PyResult<ast::StmtClassDef> {
        self.rewrite(node.range, "ClassDef", "name", &mut node.name)?;
        fold::fold_stmt_class_def(self, node)
    }
    fn fold_alias(&mut self, mut node: ast::Alias) -> PyResult<ast::Alias> {
        self.rewrite(node.range, "alias", "name", &mut node.name)?;
        if let Some(value) = node.asname.as_mut() {
            self.rewrite(node.range, "alias", "asname", value)?;
        }
        fold::fold_alias(self, node)
    }
    fn fold_keyword(&mut self, mut node: ast::Keyword) -> PyResult<ast::Keyword> {
        if let Some(value) = node.arg.as_mut() {
            self.rewrite(node.range, "keyword", "arg", value)?;
        }
        fold::fold_keyword(self, node)
    }
    fn fold_stmt_import_from(&mut self, mut node: ast::StmtImportFrom) -> PyResult<ast::StmtImportFrom> {
        if let Some(value) = node.module.as_mut() {
            self.rewrite(node.range, "ImportFrom", "module", value)?;
        }
        fold::fold_stmt_import_from(self, node)
    }
}

pub(super) fn apply(module: ast::ModModule, rows: &[Rewrite]) -> PyResult<ast::ModModule> {
    let mut folder = NameFolder { rows, lookup: rows.iter().enumerate()
        .map(|(index, row)| ((row.node_id, row.field.clone()), index)).collect(), found: BTreeSet::new() };
    let changed = module.fold(&mut folder)?;
    if folder.found.len() != rows.len() {
        return Err(crate::errors::schema_error("native name plan references missing node/field"));
    }
    Ok(changed)
}
