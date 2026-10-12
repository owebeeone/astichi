//! Complete structural module registration. Rows are closed build data, never source.
use pyo3::prelude::*;
use pyo3::types::{PyAny, PyDict, PyModule};
use rustpython_parser::ast;

use crate::artifact_decode::{Decode, Decoder};
use crate::handles::EngineHandle;
use crate::occurrence_store::NativeTemplateHandle;

#[pyfunction]
fn register_template_artifact(
    py: Python<'_>, mut engine: PyRefMut<'_, EngineHandle>, syntax_rows: &Bound<'_, PyAny>,
    semantic_package: &Bound<'_, PyDict>, origin_rows: &Bound<'_, PyDict>,
) -> PyResult<NativeTemplateHandle> {
    engine.ensure_open()?;
    let bridge=py.import("astichi.artifacts.native_bridge")?;
    let tree=bridge.getattr("validate_native_rows")?.call1((syntax_rows,semantic_package,origin_rows))?;
    let mut decoder=Decoder::new(engine.next_artifact_offset()?);
    let module=ast::ModModule::decode(&mut decoder,&tree)?;
    let copied=crate::parser_ir::convert_structural_module(py,&module,&decoder.attributes)?;
    bridge.getattr("validate_package_correspondence")?.call1((copied,semantic_package,origin_rows))?;
    let package=crate::template_package_v2::PackageBuilder::from_artifact_rows(py,semantic_package)?;
    if !bridge.getattr("snapshots_match")?.call1((package.snapshot(py)?,semantic_package))?.extract::<bool>()? {
        return Err(crate::errors::schema_error("native typed package restoration mismatch"));
    }
    let handle=crate::occurrence_store::register_template_package_mut(&mut engine,package,Some(module))?;
    engine.install_artifact_attributes(decoder.attributes);
    Ok(handle)
}

#[pyfunction]
fn template_artifact_snapshot(py: Python<'_>, engine: PyRef<'_, EngineHandle>, template: PyRef<'_, NativeTemplateHandle>) -> PyResult<Py<PyAny>> {
    engine.ensure_open()?;
    if template.owner_id()!=engine.owner_id() { return Err(crate::errors::stale_handle_error("template belongs to another native engine")); }
    let stored=engine.template(template.template_index())?;
    let module=stored.module().ok_or_else(|| crate::errors::schema_error("template has no native module"))?;
    let tree=crate::parser_ir::convert_structural_module(py,module,engine.artifact_attributes())?;
    let syntax=py.import("astichi.artifacts.codec")?.getattr("SyntaxEncoder")?.call1((tree,))?.call_method0("snapshot")?;
    let package=crate::occurrence_store::template_package_v2_snapshot(py,engine,template)?;
    let result=PyDict::new(py);
    result.set_item("syntax",syntax)?;
    result.set_item("package",package)?;
    Ok(result.into_any().unbind())
}

pub(crate) fn decode_expression_rows(py: Python<'_>,engine: &mut EngineHandle,rows: &Bound<'_,PyAny>) -> PyResult<ast::Expr> {
    engine.ensure_open()?;
    let tree=py.import("astichi.artifacts.native_bridge")?.getattr("validate_expression_rows")?.call1((rows,))?;
    let mut decoder=Decoder::new(engine.next_artifact_offset()?);
    let module=ast::ModModule::decode(&mut decoder,&tree)?;
    let value=match module.body.into_iter().next() {
        Some(ast::Stmt::Expr(node)) => *node.value,
        _ => { return Err(crate::errors::schema_error("structural literal requires one expression")); }
    };
    engine.install_artifact_attributes(decoder.attributes);
    Ok(value)
}

pub fn register_module_functions(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(register_template_artifact,m)?)?;
    m.add_function(wrap_pyfunction!(template_artifact_snapshot,m)?)?;
    Ok(())
}
