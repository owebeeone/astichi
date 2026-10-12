//! Parser-free transformations on independently owned RustPython modules.
use std::collections::BTreeMap;
use std::sync::atomic::{AtomicU64, Ordering};
use std::time::Instant;

use pyo3::prelude::*;
use pyo3::types::{PyAny, PyInt, PyModule};
use rustpython_parser::ast;

use crate::handles::EngineHandle;
use crate::occurrence_store::NativeTemplateHandle;

mod identities;
mod names;
mod shells;

static NEXT_WORKSPACE: AtomicU64 = AtomicU64::new(1);
pub(super) const NODE_LIMIT: usize = 100_000;

#[pyclass(module = "_astichi_native_engine", skip_from_py_object)]
pub(crate) struct StructuralWorkspace {
    owner_id: u64,
    workspace_id: u64,
    generation: u64,
    module: ast::ModModule,
    attributes: BTreeMap<u32, String>,
    nodes: usize,
    native_application_ns: u128,
    applied_actions: usize,
}

impl StructuralWorkspace {
    fn check(&self, engine: &EngineHandle) -> PyResult<()> {
        engine.ensure_open()?;
        if self.owner_id != engine.owner_id() {
            return Err(crate::errors::schema_error("structural workspace belongs to another engine"));
        }
        Ok(())
    }
}

#[pymethods]
impl StructuralWorkspace {
    #[getter]
    fn workspace_id(&self) -> u64 { self.workspace_id }
    #[getter]
    fn generation(&self) -> u64 { self.generation }
    #[getter]
    fn node_count(&self) -> usize { self.nodes }
    #[getter]
    fn native_application_ns(&self) -> u128 { self.native_application_ns }
    #[getter]
    fn applied_actions(&self) -> usize { self.applied_actions }
}

#[pyfunction]
fn prepare_structural_workspace(
    py: Python<'_>, engine: PyRef<'_, EngineHandle>, template: PyRef<'_, NativeTemplateHandle>,
) -> PyResult<StructuralWorkspace> {
    engine.ensure_open()?;
    if engine.owner_id() != template.owner_id() {
        return Err(crate::errors::schema_error("template belongs to another native engine"));
    }
    let module = engine.template(template.template_index())?.module()
        .ok_or_else(|| crate::errors::schema_error("template has no native module"))?.clone();
    py.check_signals()?;
    let (module, attributes, nodes) = identities::independent(module, engine.artifact_attributes())?;
    Ok(StructuralWorkspace {
        owner_id: engine.owner_id(), workspace_id: NEXT_WORKSPACE.fetch_add(1, Ordering::Relaxed),
        generation: 0, module, attributes, nodes, native_application_ns: 0, applied_actions: 0,
    })
}

#[pyfunction]
fn structural_workspace_view(
    py: Python<'_>, engine: PyRef<'_, EngineHandle>, workspace: PyRef<'_, StructuralWorkspace>,
) -> PyResult<(Py<PyAny>, Vec<(Py<PyAny>, u32)>)> {
    workspace.check(&engine)?;
    py.check_signals()?;
    crate::parser_ir::convert_structural_view(py, &workspace.module, &workspace.attributes)
}

#[pyfunction]
fn apply_structural_names(
    py: Python<'_>, engine: PyRef<'_, EngineHandle>, mut workspace: PyRefMut<'_, StructuralWorkspace>,
    workspace_id: &Bound<'_, PyAny>, generation: &Bound<'_, PyAny>, rows: &Bound<'_, PyAny>,
) -> PyResult<()> {
    workspace.check(&engine)?;
    let workspace_id = exact_identity(py, workspace_id, "workspace_id")?;
    let generation = exact_identity(py, generation, "generation")?;
    if workspace.workspace_id != workspace_id {
        return Err(crate::errors::schema_error("native plan belongs to another workspace"));
    }
    if workspace.generation != generation {
        return Err(crate::errors::schema_error("native plan generation is stale"));
    }
    let rewrites = names::validated_rows(py, rows, workspace_id)?;
    py.check_signals()?;
    let started = Instant::now();
    let changed = names::apply(workspace.module.clone(), &rewrites)?;
    py.check_signals()?;
    // Publication is the only mutation; failed/cancelled plans leave the owned
    // input and its generation unchanged.
    workspace.module = changed;
    workspace.generation += 1;
    workspace.applied_actions += rewrites.len();
    workspace.native_application_ns += started.elapsed().as_nanos();
    Ok(())
}

#[pyfunction]
fn apply_structural_statements(
    py: Python<'_>, engine: PyRef<'_, EngineHandle>, mut workspace: PyRefMut<'_, StructuralWorkspace>,
    workspace_id: &Bound<'_, PyAny>, generation: &Bound<'_, PyAny>, rows: &Bound<'_, PyAny>,
) -> PyResult<()> {
    workspace.check(&engine)?;
    let workspace_id = exact_identity(py, workspace_id, "workspace_id")?;
    let generation = exact_identity(py, generation, "generation")?;
    if workspace.workspace_id != workspace_id {
        return Err(crate::errors::schema_error("native plan belongs to another workspace"));
    }
    if workspace.generation != generation {
        return Err(crate::errors::schema_error("native plan generation is stale"));
    }
    let splices = shells::validated_rows(py, rows)?;
    py.check_signals()?;
    let started = Instant::now();
    let (changed, nodes) = shells::apply(workspace.module.clone(), &splices)?;
    py.check_signals()?;
    workspace.module = changed;
    workspace.nodes = nodes;
    workspace.generation += 1;
    workspace.applied_actions += splices.len();
    workspace.native_application_ns += started.elapsed().as_nanos();
    Ok(())
}

fn exact_identity(py: Python<'_>, value: &Bound<'_, PyAny>, field: &str) -> PyResult<u64> {
    if !value.get_type().is(&py.get_type::<PyInt>()) {
        return Err(crate::errors::schema_error(&format!("native plan {field} requires an exact integer")));
    }
    value.extract::<u64>().map_err(|_| crate::errors::schema_error(&format!("native plan {field} requires a bounded nonnegative identity")))
}

pub(crate) fn register_module_functions(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_class::<StructuralWorkspace>()?;
    m.add_function(wrap_pyfunction!(prepare_structural_workspace, m)?)?;
    m.add_function(wrap_pyfunction!(structural_workspace_view, m)?)?;
    m.add_function(wrap_pyfunction!(apply_structural_names, m)?)?;
    m.add_function(wrap_pyfunction!(apply_structural_statements, m)?)?;
    Ok(())
}
