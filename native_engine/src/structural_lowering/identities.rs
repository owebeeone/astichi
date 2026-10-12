//! Workspace-local stable identities are independent of source coordinates.
use std::collections::BTreeMap;

use pyo3::prelude::*;
use rustpython_ast::fold::{Fold, Foldable};
use rustpython_parser::ast;
use rustpython_parser::text_size::{TextRange, TextSize};

struct IndependentIdentity<'a> {
    original: &'a BTreeMap<u32, String>,
    attributes: BTreeMap<u32, String>,
    count: usize,
}

impl Fold<TextRange> for IndependentIdentity<'_> {
    type TargetU = TextRange;
    type Error = PyErr;
    type UserContext = ();

    fn will_map_user(&mut self, _user: &TextRange) {}
    fn map_user(&mut self, range: TextRange, _context: ()) -> PyResult<TextRange> {
        self.count += 1;
        if self.count > super::NODE_LIMIT {
            return Err(crate::errors::schema_error("expanded native node budget exceeds 100000"));
        }
        let start = (self.count as u32) * 2;
        if let Some(attributes) = self.original.get(&range.start().to_u32()) {
            self.attributes.insert(start, attributes.clone());
        }
        Ok(TextRange::new(TextSize::from(start), TextSize::from(start + 1)))
    }
}

pub(super) fn independent(
    module: ast::ModModule, original: &BTreeMap<u32, String>,
) -> PyResult<(ast::ModModule, BTreeMap<u32, String>, usize)> {
    let mut identity = IndependentIdentity { original, attributes: BTreeMap::new(), count: 0 };
    let copied = module.fold(&mut identity)?;
    Ok((copied, identity.attributes, identity.count))
}
