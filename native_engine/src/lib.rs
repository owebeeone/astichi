use pyo3::prelude::*;
use pyo3::types::PyModule;

mod artifact_codec;
mod artifact_decode;
mod structural_lowering;
mod capabilities;
mod engine;
mod errors;
mod handles;
mod materialize_ir;
mod occurrence_store;
mod parser_ir;
mod surface_registry;
mod template_extract;
mod template_package_v2;

#[pyfunction]
fn version() -> &'static str {
    capabilities::VERSION
}

#[pyfunction(name = "capabilities")]
fn capabilities_py(py: Python<'_>) -> PyResult<Py<PyAny>> {
    capabilities::snapshot(py)
}

#[pyfunction]
fn self_test(py: Python<'_>) -> PyResult<bool> {
    let mut handle = engine::create(py, None)?;
    handle.snapshot_dict(py)?;
    handle.close();
    Ok(true)
}

#[pymodule]
fn _astichi_native_engine(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(version, m)?)?;
    m.add_function(wrap_pyfunction!(capabilities_py, m)?)?;
    m.add_function(wrap_pyfunction!(self_test, m)?)?;
    artifact_codec::register_module_functions(m)?;
    structural_lowering::register_module_functions(m)?;
    engine::register_module_functions(m)?;
    materialize_ir::register_module_functions(m)?;
    occurrence_store::register_module_functions(m)?;
    parser_ir::register_module_functions(m)?;
    surface_registry::register_module_functions(m)?;
    template_extract::register_module_functions(m)?;
    template_package_v2::register_module_functions(m)?;
    Ok(())
}
