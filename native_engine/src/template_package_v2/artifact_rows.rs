//! Complete typed package import; no source text, engine handles or callbacks.
use super::*;

fn rows<T>(value: &Bound<'_,PyAny>, mut decode: impl FnMut(Bound<'_,PyAny>)->PyResult<T>) -> PyResult<Vec<T>> {
    value.try_iter()?.map(|item| decode(item?)).collect()
}
impl PackageBuilder {
    pub(crate) fn from_artifact_rows(py: Python<'_>, snapshot: &Bound<'_,PyAny>) -> PyResult<Self> {
        let source=py.import("astichi.lower_engine.package_v2")?.getattr("package_from_snapshot")?.call1((snapshot,))?;
        let strings: Vec<String>=source.getattr("_strings")?.extract()?;
        let paths: Vec<Vec<String>>=source.getattr("_paths")?.extract()?;
        let ast_paths: Vec<String>=source.getattr("_ast_path_texts")?.extract()?;
        let binding_sets=rows(&source.getattr("binding_sets")?,|row| Ok((row.getattr("binding_set_id")?.extract::<usize>()?,row.getattr("name_ids")?.extract::<Vec<usize>>()?)))?;
        let binding_set_index=binding_sets.iter().map(|(id,names)| (names.iter().map(|id| strings[*id].clone()).collect(),*id)).collect();
        Ok(Self {
            surface_bundle_signature_id: source.getattr("surface_bundle_signature_id")?.extract()?,
            template_key_id: source.getattr("template_key_id")?.extract()?,
            source_summary_id: source.getattr("source_summary_id")?.extract()?,
            string_index: strings.iter().enumerate().map(|(i,s)| (s.clone(),i)).collect(), strings,
            path_index: paths.iter().enumerate().map(|(i,s)| (s.clone(),i)).collect(), paths,
            ast_path_index: ast_paths.iter().enumerate().map(|(i,s)| (s.clone(),i)).collect(), ast_paths,
            binding_sets, binding_set_index,

            locators: rows(&source.getattr("locators")?, |row| Ok(LocatorRow {
                locator_id: row.getattr("locator_id")?.extract()?,
                ast_path_id: row.getattr("ast_path_id")?.extract()?,
                role_key_id: row.getattr("role_key_id")?.extract()?,
                parent_locator_id: row.getattr("parent_locator_id")?.extract()?,
                authored_summary_id: row.getattr("authored_summary_id")?.extract()?,
                materialization_anchor_id: row.getattr("materialization_anchor_id")?.extract()?,
            }))?,
            records: rows(&source.getattr("records")?, |row| Ok(RecordRow {
                template_record_id: row.getattr("template_record_id")?.extract()?,
                surface_key_id: row.getattr("surface_key_id")?.extract()?,
                locator_id: row.getattr("locator_id")?.extract()?,
                resource_name_id: row.getattr("resource_name_id")?.extract()?,
                inventory_kind_id: row.getattr("inventory_kind_id")?.extract()?,
                owner_path_id: row.getattr("owner_path_id")?.extract()?,
                semantic_summary_id: row.getattr("semantic_summary_id")?.extract()?,
            }))?,
            scopes: rows(&source.getattr("scopes")?, |row| Ok(ScopeRow {
                scope_id: row.getattr("scope_id")?.extract()?,
                parent_scope_id: row.getattr("parent_scope_id")?.extract()?,
                scope_kind_id: row.getattr("scope_kind_id")?.extract()?,
                ast_path_id: row.getattr("ast_path_id")?.extract()?,
                owner_path_id: row.getattr("owner_path_id")?.extract()?,
                local_binding_set_id: row.getattr("local_binding_set_id")?.extract()?,
                argument_set_id: row.getattr("argument_set_id")?.extract()?,
                start_line: row.getattr("start_line")?.extract()?,
            }))?,
            markers: rows(&source.getattr("markers")?, |row| Ok(MarkerRow {
                marker_id: row.getattr("marker_id")?.extract()?,
                source_order: row.getattr("source_order")?.extract()?,
                marker_kind_id: row.getattr("marker_kind_id")?.extract()?,
                source_name_id: row.getattr("source_name_id")?.extract()?,
                operation_key_id: row.getattr("operation_key_id")?.extract()?,
                scope_id: row.getattr("scope_id")?.extract()?,
                owner_path_id: row.getattr("owner_path_id")?.extract()?,
                ast_path_id: row.getattr("ast_path_id")?.extract()?,
                statement_path_id: row.getattr("statement_path_id")?.extract()?,
                resource_name_id: row.getattr("resource_name_id")?.extract()?,
                flags: row.getattr("flags")?.extract()?,
            }))?,
            pyimport_markers: rows(&source.getattr("pyimport_markers")?, |row| Ok(PyImportMarkerRow {
                pyimport_marker_id: row.getattr("pyimport_marker_id")?.extract()?,
                marker_id: row.getattr("marker_id")?.extract()?,
                module_path_id: row.getattr("module_path_id")?.extract()?,
                name_ids: row.getattr("name_ids")?.extract()?,
                as_name_id: row.getattr("as_name_id")?.extract()?,
                flags: row.getattr("flags")?.extract()?,
            }))?,
            managed_imports: rows(&source.getattr("managed_imports")?, |row| Ok(ManagedImportRow {
                managed_import_id: row.getattr("managed_import_id")?.extract()?,
                marker_id: row.getattr("marker_id")?.extract()?,
                source_order: row.getattr("source_order")?.extract()?,
                scope_id: row.getattr("scope_id")?.extract()?,
                module_path_id: row.getattr("module_path_id")?.extract()?,
                final_local_name_id: row.getattr("final_local_name_id")?.extract()?,
                original_symbol_id: row.getattr("original_symbol_id")?.extract()?,
                flags: row.getattr("flags")?.extract()?,
            }))?,
            comment_markers: rows(&source.getattr("comment_markers")?, |row| Ok(CommentMarkerRow {
                comment_marker_id: row.getattr("comment_marker_id")?.extract()?,
                marker_id: row.getattr("marker_id")?.extract()?,
                payload_id: row.getattr("payload_id")?.extract()?,
                flags: row.getattr("flags")?.extract()?,
            }))?,
            ref_markers: rows(&source.getattr("ref_markers")?, |row| Ok(RefMarkerRow {
                ref_marker_id: row.getattr("ref_marker_id")?.extract()?,
                marker_id: row.getattr("marker_id")?.extract()?,
                ref_kind_id: row.getattr("ref_kind_id")?.extract()?,
                context_id: row.getattr("context_id")?.extract()?,
                sentinel_attr_id: row.getattr("sentinel_attr_id")?.extract()?,
                literal_path_id: row.getattr("literal_path_id")?.extract()?,
                flags: row.getattr("flags")?.extract()?,
            }))?,
            unroll_markers: rows(&source.getattr("unroll_markers")?, |row| Ok(UnrollMarkerRow {
                unroll_marker_id: row.getattr("unroll_marker_id")?.extract()?,
                marker_id: row.getattr("marker_id")?.extract()?,
                statement_path_id: row.getattr("statement_path_id")?.extract()?,
                target_ast_path_id: row.getattr("target_ast_path_id")?.extract()?,
                iter_ast_path_id: row.getattr("iter_ast_path_id")?.extract()?,
                domain_ast_path_id: row.getattr("domain_ast_path_id")?.extract()?,
                body_path_id: row.getattr("body_path_id")?.extract()?,
                orelse_path_id: row.getattr("orelse_path_id")?.extract()?,
                target_binding_set_id: row.getattr("target_binding_set_id")?.extract()?,
                domain_shape_id: row.getattr("domain_shape_id")?.extract()?,
                flags: row.getattr("flags")?.extract()?,
            }))?,
        })
    }
}
