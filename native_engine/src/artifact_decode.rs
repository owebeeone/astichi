// Closed RustPython 0.4 structural constructors. No source parser is used.
// Keep this catalog aligned with parser_ir's forward emitter and v1 syntax catalog.
use pyo3::prelude::*;
use pyo3::types::{PyAny, PyBool, PyBytes, PyComplex, PyFloat, PyInt, PyList, PyString, PyTuple};
use rustpython_parser::ast;
use rustpython_parser::text_size::{TextRange, TextSize};
use std::collections::BTreeMap;

pub(crate) struct Decoder {
    pub(crate) attributes: BTreeMap<u32, String>,
    next_offset: u32,
}
impl Decoder {
    pub(crate) fn new(next_offset: u32) -> Self {
        Self { attributes: BTreeMap::new(), next_offset }
    }
    fn range(&mut self, node: &Bound<'_, PyAny>) -> PyResult<TextRange> {
        let start = self.next_offset;
        self.next_offset = start.checked_add(2).ok_or_else(|| crate::errors::schema_error("native artifact location capacity exceeded"))?;
        let encoded: String = node.py().import("astichi.artifacts.native_bridge")?.getattr("encode_attributes")?.call1((node,))?.extract()?;
        self.attributes.insert(start, encoded);
        Ok(TextRange::new(TextSize::from(start), TextSize::from(start + 1)))
    }
}
fn kind(node: &Bound<'_, PyAny>) -> PyResult<String> {
    node.get_type().name()?.extract()
}
pub(crate) trait Decode: Sized {
    fn decode(decoder: &mut Decoder, node: &Bound<'_, PyAny>) -> PyResult<Self>;
}
impl<T: Decode> Decode for Box<T> {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> { Ok(Box::new(T::decode(d,n)?)) }
}
impl<T: Decode> Decode for Option<T> {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        if n.is_none() { Ok(None) } else { Ok(Some(T::decode(d,n)?)) }
    }
}
impl<T: Decode> Decode for Vec<T> {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        n.cast::<PyList>()?.iter().map(|item| T::decode(d,&item)).collect()
    }
}
impl Decode for String {
    fn decode(_: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> { n.extract() }
}
impl Decode for bool {
    fn decode(_: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        let value: u8=n.extract()?;
        if value > 1 { return Err(crate::errors::schema_error("boolean AST flag must be 0 or 1")); }
        Ok(value != 0)
    }
}
impl Decode for ast::Identifier {
    fn decode(_: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> { Ok(ast::Identifier::new(n.extract::<String>()?)) }
}
impl Decode for ast::Int {
    fn decode(_: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> { Ok(ast::Int::new(n.extract::<u32>()?)) }
}
impl Decode for ast::ConversionFlag {
    fn decode(_: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        match n.extract::<i32>()? {
            -1 => Ok(ast::ConversionFlag::None), 115 => Ok(ast::ConversionFlag::Str),
            97 => Ok(ast::ConversionFlag::Ascii), 114 => Ok(ast::ConversionFlag::Repr),
            _ => Err(crate::errors::schema_error("unsupported formatted-value conversion")),
        }
    }
}
impl Decode for ast::Constant {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        if n.is_none() { return Ok(ast::Constant::None); }
        if n.is(n.py().Ellipsis().bind(n.py())) { return Ok(ast::Constant::Ellipsis); }
        if let Ok(v)=n.cast::<PyBool>() { return Ok(ast::Constant::Bool(v.extract()?)); }
        if let Ok(v)=n.cast::<PyInt>() {
            let decimal: String=n.py().import("astichi.artifacts.scalars")?.getattr("integer_to_decimal")?.call1((v,))?.extract()?;
            let value=decimal.parse().map_err(|_| crate::errors::schema_error("invalid structural integer"))?;
            return Ok(ast::Constant::Int(value));
        }
        if let Ok(v)=n.cast::<PyFloat>() { return Ok(ast::Constant::Float(v.extract()?)); }
        if let Ok(v)=n.cast::<PyComplex>() { return Ok(ast::Constant::Complex { real: v.real(), imag: v.imag() }); }
        if let Ok(v)=n.cast::<PyString>() { return Ok(ast::Constant::Str(v.extract()?)); }
        if let Ok(v)=n.cast::<PyBytes>() { return Ok(ast::Constant::Bytes(v.as_bytes().to_vec())); }
        if let Ok(v)=n.cast::<PyTuple>() {
            return Ok(ast::Constant::Tuple(v.iter().map(|item| Self::decode(d,&item)).collect::<PyResult<_>>()?));
        }
        Err(crate::errors::schema_error("unsupported native Constant value"))
    }
}

impl Decode for ast::Stmt {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        match kind(n)?.as_str() {
            "FunctionDef" => Ok(Self::FunctionDef(ast::StmtFunctionDef::decode(d,n)?)),
            "AsyncFunctionDef" => Ok(Self::AsyncFunctionDef(ast::StmtAsyncFunctionDef::decode(d,n)?)),
            "ClassDef" => Ok(Self::ClassDef(ast::StmtClassDef::decode(d,n)?)),
            "Return" => Ok(Self::Return(ast::StmtReturn::decode(d,n)?)),
            "Delete" => Ok(Self::Delete(ast::StmtDelete::decode(d,n)?)),
            "Assign" => Ok(Self::Assign(ast::StmtAssign::decode(d,n)?)),
            "TypeAlias" => Ok(Self::TypeAlias(ast::StmtTypeAlias::decode(d,n)?)),
            "AugAssign" => Ok(Self::AugAssign(ast::StmtAugAssign::decode(d,n)?)),
            "AnnAssign" => Ok(Self::AnnAssign(ast::StmtAnnAssign::decode(d,n)?)),
            "For" => Ok(Self::For(ast::StmtFor::decode(d,n)?)),
            "AsyncFor" => Ok(Self::AsyncFor(ast::StmtAsyncFor::decode(d,n)?)),
            "While" => Ok(Self::While(ast::StmtWhile::decode(d,n)?)),
            "If" => Ok(Self::If(ast::StmtIf::decode(d,n)?)),
            "With" => Ok(Self::With(ast::StmtWith::decode(d,n)?)),
            "AsyncWith" => Ok(Self::AsyncWith(ast::StmtAsyncWith::decode(d,n)?)),
            "Match" => Ok(Self::Match(ast::StmtMatch::decode(d,n)?)),
            "Raise" => Ok(Self::Raise(ast::StmtRaise::decode(d,n)?)),
            "Try" => Ok(Self::Try(ast::StmtTry::decode(d,n)?)),
            "TryStar" => Ok(Self::TryStar(ast::StmtTryStar::decode(d,n)?)),
            "Assert" => Ok(Self::Assert(ast::StmtAssert::decode(d,n)?)),
            "Import" => Ok(Self::Import(ast::StmtImport::decode(d,n)?)),
            "ImportFrom" => Ok(Self::ImportFrom(ast::StmtImportFrom::decode(d,n)?)),
            "Global" => Ok(Self::Global(ast::StmtGlobal::decode(d,n)?)),
            "Nonlocal" => Ok(Self::Nonlocal(ast::StmtNonlocal::decode(d,n)?)),
            "Expr" => Ok(Self::Expr(ast::StmtExpr::decode(d,n)?)),
            "Pass" => Ok(Self::Pass(ast::StmtPass::decode(d,n)?)),
            "Break" => Ok(Self::Break(ast::StmtBreak::decode(d,n)?)),
            "Continue" => Ok(Self::Continue(ast::StmtContinue::decode(d,n)?)),
            _ => Err(crate::errors::schema_error("unsupported native Stmt node")),
        }
    }
}

impl Decode for ast::Expr {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        match kind(n)?.as_str() {
            "BoolOp" => Ok(Self::BoolOp(ast::ExprBoolOp::decode(d,n)?)),
            "NamedExpr" => Ok(Self::NamedExpr(ast::ExprNamedExpr::decode(d,n)?)),
            "BinOp" => Ok(Self::BinOp(ast::ExprBinOp::decode(d,n)?)),
            "UnaryOp" => Ok(Self::UnaryOp(ast::ExprUnaryOp::decode(d,n)?)),
            "Lambda" => Ok(Self::Lambda(ast::ExprLambda::decode(d,n)?)),
            "IfExp" => Ok(Self::IfExp(ast::ExprIfExp::decode(d,n)?)),
            "Dict" => Ok(Self::Dict(ast::ExprDict::decode(d,n)?)),
            "Set" => Ok(Self::Set(ast::ExprSet::decode(d,n)?)),
            "ListComp" => Ok(Self::ListComp(ast::ExprListComp::decode(d,n)?)),
            "SetComp" => Ok(Self::SetComp(ast::ExprSetComp::decode(d,n)?)),
            "DictComp" => Ok(Self::DictComp(ast::ExprDictComp::decode(d,n)?)),
            "GeneratorExp" => Ok(Self::GeneratorExp(ast::ExprGeneratorExp::decode(d,n)?)),
            "Await" => Ok(Self::Await(ast::ExprAwait::decode(d,n)?)),
            "Yield" => Ok(Self::Yield(ast::ExprYield::decode(d,n)?)),
            "YieldFrom" => Ok(Self::YieldFrom(ast::ExprYieldFrom::decode(d,n)?)),
            "Compare" => Ok(Self::Compare(ast::ExprCompare::decode(d,n)?)),
            "Call" => Ok(Self::Call(ast::ExprCall::decode(d,n)?)),
            "FormattedValue" => Ok(Self::FormattedValue(ast::ExprFormattedValue::decode(d,n)?)),
            "JoinedStr" => Ok(Self::JoinedStr(ast::ExprJoinedStr::decode(d,n)?)),
            "Constant" => Ok(Self::Constant(ast::ExprConstant::decode(d,n)?)),
            "Attribute" => Ok(Self::Attribute(ast::ExprAttribute::decode(d,n)?)),
            "Subscript" => Ok(Self::Subscript(ast::ExprSubscript::decode(d,n)?)),
            "Starred" => Ok(Self::Starred(ast::ExprStarred::decode(d,n)?)),
            "Name" => Ok(Self::Name(ast::ExprName::decode(d,n)?)),
            "List" => Ok(Self::List(ast::ExprList::decode(d,n)?)),
            "Tuple" => Ok(Self::Tuple(ast::ExprTuple::decode(d,n)?)),
            "Slice" => Ok(Self::Slice(ast::ExprSlice::decode(d,n)?)),
            _ => Err(crate::errors::schema_error("unsupported native Expr node")),
        }
    }
}

impl Decode for ast::ExprContext {
    fn decode(_d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        match kind(n)?.as_str() {
            "Load" => Ok(Self::Load),
            "Store" => Ok(Self::Store),
            "Del" => Ok(Self::Del),
            _ => Err(crate::errors::schema_error("unsupported native ExprContext node")),
        }
    }
}

impl Decode for ast::BoolOp {
    fn decode(_d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        match kind(n)?.as_str() {
            "And" => Ok(Self::And),
            "Or" => Ok(Self::Or),
            _ => Err(crate::errors::schema_error("unsupported native BoolOp node")),
        }
    }
}

impl Decode for ast::Operator {
    fn decode(_d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        match kind(n)?.as_str() {
            "Add" => Ok(Self::Add),
            "Sub" => Ok(Self::Sub),
            "Mult" => Ok(Self::Mult),
            "MatMult" => Ok(Self::MatMult),
            "Div" => Ok(Self::Div),
            "Mod" => Ok(Self::Mod),
            "Pow" => Ok(Self::Pow),
            "LShift" => Ok(Self::LShift),
            "RShift" => Ok(Self::RShift),
            "BitOr" => Ok(Self::BitOr),
            "BitXor" => Ok(Self::BitXor),
            "BitAnd" => Ok(Self::BitAnd),
            "FloorDiv" => Ok(Self::FloorDiv),
            _ => Err(crate::errors::schema_error("unsupported native Operator node")),
        }
    }
}

impl Decode for ast::UnaryOp {
    fn decode(_d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        match kind(n)?.as_str() {
            "Invert" => Ok(Self::Invert),
            "Not" => Ok(Self::Not),
            "UAdd" => Ok(Self::UAdd),
            "USub" => Ok(Self::USub),
            _ => Err(crate::errors::schema_error("unsupported native UnaryOp node")),
        }
    }
}

impl Decode for ast::CmpOp {
    fn decode(_d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        match kind(n)?.as_str() {
            "Eq" => Ok(Self::Eq),
            "NotEq" => Ok(Self::NotEq),
            "Lt" => Ok(Self::Lt),
            "LtE" => Ok(Self::LtE),
            "Gt" => Ok(Self::Gt),
            "GtE" => Ok(Self::GtE),
            "Is" => Ok(Self::Is),
            "IsNot" => Ok(Self::IsNot),
            "In" => Ok(Self::In),
            "NotIn" => Ok(Self::NotIn),
            _ => Err(crate::errors::schema_error("unsupported native CmpOp node")),
        }
    }
}

impl Decode for ast::ExceptHandler {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        match kind(n)?.as_str() {
            "ExceptHandler" => Ok(Self::ExceptHandler(ast::ExceptHandlerExceptHandler::decode(d,n)?)),
            _ => Err(crate::errors::schema_error("unsupported native ExceptHandler node")),
        }
    }
}

impl Decode for ast::Pattern {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        match kind(n)?.as_str() {
            "MatchValue" => Ok(Self::MatchValue(ast::PatternMatchValue::decode(d,n)?)),
            "MatchSingleton" => Ok(Self::MatchSingleton(ast::PatternMatchSingleton::decode(d,n)?)),
            "MatchSequence" => Ok(Self::MatchSequence(ast::PatternMatchSequence::decode(d,n)?)),
            "MatchMapping" => Ok(Self::MatchMapping(ast::PatternMatchMapping::decode(d,n)?)),
            "MatchClass" => Ok(Self::MatchClass(ast::PatternMatchClass::decode(d,n)?)),
            "MatchStar" => Ok(Self::MatchStar(ast::PatternMatchStar::decode(d,n)?)),
            "MatchAs" => Ok(Self::MatchAs(ast::PatternMatchAs::decode(d,n)?)),
            "MatchOr" => Ok(Self::MatchOr(ast::PatternMatchOr::decode(d,n)?)),
            _ => Err(crate::errors::schema_error("unsupported native Pattern node")),
        }
    }
}

impl Decode for ast::TypeIgnore {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        match kind(n)?.as_str() {
            "TypeIgnore" => Ok(Self::TypeIgnore(ast::TypeIgnoreTypeIgnore::decode(d,n)?)),
            _ => Err(crate::errors::schema_error("unsupported native TypeIgnore node")),
        }
    }
}

impl Decode for ast::TypeParam {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        match kind(n)?.as_str() {
            "TypeVar" => Ok(Self::TypeVar(ast::TypeParamTypeVar::decode(d,n)?)),
            "ParamSpec" => Ok(Self::ParamSpec(ast::TypeParamParamSpec::decode(d,n)?)),
            "TypeVarTuple" => Ok(Self::TypeVarTuple(ast::TypeParamTypeVarTuple::decode(d,n)?)),
            _ => Err(crate::errors::schema_error("unsupported native TypeParam node")),
        }
    }
}

impl Decode for ast::ModModule {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            body: Decode::decode(d, &n.getattr("body")?)?,
            type_ignores: Decode::decode(d, &n.getattr("type_ignores")?)?,
        })
    }
}

impl Decode for ast::StmtFunctionDef {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            name: Decode::decode(d, &n.getattr("name")?)?,
            args: Decode::decode(d, &n.getattr("args")?)?,
            body: Decode::decode(d, &n.getattr("body")?)?,
            decorator_list: Decode::decode(d, &n.getattr("decorator_list")?)?,
            returns: Decode::decode(d, &n.getattr("returns")?)?,
            type_comment: Decode::decode(d, &n.getattr("type_comment")?)?,
            type_params: Decode::decode(d, &n.getattr("type_params")?)?,
        })
    }
}

impl Decode for ast::StmtAsyncFunctionDef {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            name: Decode::decode(d, &n.getattr("name")?)?,
            args: Decode::decode(d, &n.getattr("args")?)?,
            body: Decode::decode(d, &n.getattr("body")?)?,
            decorator_list: Decode::decode(d, &n.getattr("decorator_list")?)?,
            returns: Decode::decode(d, &n.getattr("returns")?)?,
            type_comment: Decode::decode(d, &n.getattr("type_comment")?)?,
            type_params: Decode::decode(d, &n.getattr("type_params")?)?,
        })
    }
}

impl Decode for ast::StmtClassDef {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            name: Decode::decode(d, &n.getattr("name")?)?,
            bases: Decode::decode(d, &n.getattr("bases")?)?,
            keywords: Decode::decode(d, &n.getattr("keywords")?)?,
            body: Decode::decode(d, &n.getattr("body")?)?,
            decorator_list: Decode::decode(d, &n.getattr("decorator_list")?)?,
            type_params: Decode::decode(d, &n.getattr("type_params")?)?,
        })
    }
}

impl Decode for ast::StmtReturn {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            value: Decode::decode(d, &n.getattr("value")?)?,
        })
    }
}

impl Decode for ast::StmtDelete {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            targets: Decode::decode(d, &n.getattr("targets")?)?,
        })
    }
}

impl Decode for ast::StmtAssign {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            targets: Decode::decode(d, &n.getattr("targets")?)?,
            value: Decode::decode(d, &n.getattr("value")?)?,
            type_comment: Decode::decode(d, &n.getattr("type_comment")?)?,
        })
    }
}

impl Decode for ast::StmtTypeAlias {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            name: Decode::decode(d, &n.getattr("name")?)?,
            type_params: Decode::decode(d, &n.getattr("type_params")?)?,
            value: Decode::decode(d, &n.getattr("value")?)?,
        })
    }
}

impl Decode for ast::StmtAugAssign {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            target: Decode::decode(d, &n.getattr("target")?)?,
            op: Decode::decode(d, &n.getattr("op")?)?,
            value: Decode::decode(d, &n.getattr("value")?)?,
        })
    }
}

impl Decode for ast::StmtAnnAssign {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            target: Decode::decode(d, &n.getattr("target")?)?,
            annotation: Decode::decode(d, &n.getattr("annotation")?)?,
            value: Decode::decode(d, &n.getattr("value")?)?,
            simple: Decode::decode(d, &n.getattr("simple")?)?,
        })
    }
}

impl Decode for ast::StmtFor {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            target: Decode::decode(d, &n.getattr("target")?)?,
            iter: Decode::decode(d, &n.getattr("iter")?)?,
            body: Decode::decode(d, &n.getattr("body")?)?,
            orelse: Decode::decode(d, &n.getattr("orelse")?)?,
            type_comment: Decode::decode(d, &n.getattr("type_comment")?)?,
        })
    }
}

impl Decode for ast::StmtAsyncFor {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            target: Decode::decode(d, &n.getattr("target")?)?,
            iter: Decode::decode(d, &n.getattr("iter")?)?,
            body: Decode::decode(d, &n.getattr("body")?)?,
            orelse: Decode::decode(d, &n.getattr("orelse")?)?,
            type_comment: Decode::decode(d, &n.getattr("type_comment")?)?,
        })
    }
}

impl Decode for ast::StmtWhile {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            test: Decode::decode(d, &n.getattr("test")?)?,
            body: Decode::decode(d, &n.getattr("body")?)?,
            orelse: Decode::decode(d, &n.getattr("orelse")?)?,
        })
    }
}

impl Decode for ast::StmtIf {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            test: Decode::decode(d, &n.getattr("test")?)?,
            body: Decode::decode(d, &n.getattr("body")?)?,
            orelse: Decode::decode(d, &n.getattr("orelse")?)?,
        })
    }
}

impl Decode for ast::StmtWith {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            items: Decode::decode(d, &n.getattr("items")?)?,
            body: Decode::decode(d, &n.getattr("body")?)?,
            type_comment: Decode::decode(d, &n.getattr("type_comment")?)?,
        })
    }
}

impl Decode for ast::StmtAsyncWith {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            items: Decode::decode(d, &n.getattr("items")?)?,
            body: Decode::decode(d, &n.getattr("body")?)?,
            type_comment: Decode::decode(d, &n.getattr("type_comment")?)?,
        })
    }
}

impl Decode for ast::StmtMatch {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            subject: Decode::decode(d, &n.getattr("subject")?)?,
            cases: Decode::decode(d, &n.getattr("cases")?)?,
        })
    }
}

impl Decode for ast::StmtRaise {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            exc: Decode::decode(d, &n.getattr("exc")?)?,
            cause: Decode::decode(d, &n.getattr("cause")?)?,
        })
    }
}

impl Decode for ast::StmtTry {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            body: Decode::decode(d, &n.getattr("body")?)?,
            handlers: Decode::decode(d, &n.getattr("handlers")?)?,
            orelse: Decode::decode(d, &n.getattr("orelse")?)?,
            finalbody: Decode::decode(d, &n.getattr("finalbody")?)?,
        })
    }
}

impl Decode for ast::StmtTryStar {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            body: Decode::decode(d, &n.getattr("body")?)?,
            handlers: Decode::decode(d, &n.getattr("handlers")?)?,
            orelse: Decode::decode(d, &n.getattr("orelse")?)?,
            finalbody: Decode::decode(d, &n.getattr("finalbody")?)?,
        })
    }
}

impl Decode for ast::StmtAssert {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            test: Decode::decode(d, &n.getattr("test")?)?,
            msg: Decode::decode(d, &n.getattr("msg")?)?,
        })
    }
}

impl Decode for ast::StmtImport {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            names: Decode::decode(d, &n.getattr("names")?)?,
        })
    }
}

impl Decode for ast::StmtImportFrom {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            module: Decode::decode(d, &n.getattr("module")?)?,
            names: Decode::decode(d, &n.getattr("names")?)?,
            level: Decode::decode(d, &n.getattr("level")?)?,
        })
    }
}

impl Decode for ast::StmtGlobal {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            names: Decode::decode(d, &n.getattr("names")?)?,
        })
    }
}

impl Decode for ast::StmtNonlocal {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            names: Decode::decode(d, &n.getattr("names")?)?,
        })
    }
}

impl Decode for ast::StmtExpr {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            value: Decode::decode(d, &n.getattr("value")?)?,
        })
    }
}

impl Decode for ast::StmtPass {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
        })
    }
}

impl Decode for ast::StmtBreak {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
        })
    }
}

impl Decode for ast::StmtContinue {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
        })
    }
}

impl Decode for ast::ExprBoolOp {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            op: Decode::decode(d, &n.getattr("op")?)?,
            values: Decode::decode(d, &n.getattr("values")?)?,
        })
    }
}

impl Decode for ast::ExprNamedExpr {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            target: Decode::decode(d, &n.getattr("target")?)?,
            value: Decode::decode(d, &n.getattr("value")?)?,
        })
    }
}

impl Decode for ast::ExprBinOp {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            left: Decode::decode(d, &n.getattr("left")?)?,
            op: Decode::decode(d, &n.getattr("op")?)?,
            right: Decode::decode(d, &n.getattr("right")?)?,
        })
    }
}

impl Decode for ast::ExprUnaryOp {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            op: Decode::decode(d, &n.getattr("op")?)?,
            operand: Decode::decode(d, &n.getattr("operand")?)?,
        })
    }
}

impl Decode for ast::ExprLambda {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            args: Decode::decode(d, &n.getattr("args")?)?,
            body: Decode::decode(d, &n.getattr("body")?)?,
        })
    }
}

impl Decode for ast::ExprIfExp {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            test: Decode::decode(d, &n.getattr("test")?)?,
            body: Decode::decode(d, &n.getattr("body")?)?,
            orelse: Decode::decode(d, &n.getattr("orelse")?)?,
        })
    }
}

impl Decode for ast::ExprDict {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            keys: Decode::decode(d, &n.getattr("keys")?)?,
            values: Decode::decode(d, &n.getattr("values")?)?,
        })
    }
}

impl Decode for ast::ExprSet {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            elts: Decode::decode(d, &n.getattr("elts")?)?,
        })
    }
}

impl Decode for ast::ExprListComp {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            elt: Decode::decode(d, &n.getattr("elt")?)?,
            generators: Decode::decode(d, &n.getattr("generators")?)?,
        })
    }
}

impl Decode for ast::ExprSetComp {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            elt: Decode::decode(d, &n.getattr("elt")?)?,
            generators: Decode::decode(d, &n.getattr("generators")?)?,
        })
    }
}

impl Decode for ast::ExprDictComp {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            key: Decode::decode(d, &n.getattr("key")?)?,
            value: Decode::decode(d, &n.getattr("value")?)?,
            generators: Decode::decode(d, &n.getattr("generators")?)?,
        })
    }
}

impl Decode for ast::ExprGeneratorExp {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            elt: Decode::decode(d, &n.getattr("elt")?)?,
            generators: Decode::decode(d, &n.getattr("generators")?)?,
        })
    }
}

impl Decode for ast::ExprAwait {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            value: Decode::decode(d, &n.getattr("value")?)?,
        })
    }
}

impl Decode for ast::ExprYield {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            value: Decode::decode(d, &n.getattr("value")?)?,
        })
    }
}

impl Decode for ast::ExprYieldFrom {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            value: Decode::decode(d, &n.getattr("value")?)?,
        })
    }
}

impl Decode for ast::ExprCompare {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            left: Decode::decode(d, &n.getattr("left")?)?,
            ops: Decode::decode(d, &n.getattr("ops")?)?,
            comparators: Decode::decode(d, &n.getattr("comparators")?)?,
        })
    }
}

impl Decode for ast::ExprCall {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            func: Decode::decode(d, &n.getattr("func")?)?,
            args: Decode::decode(d, &n.getattr("args")?)?,
            keywords: Decode::decode(d, &n.getattr("keywords")?)?,
        })
    }
}

impl Decode for ast::ExprFormattedValue {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            value: Decode::decode(d, &n.getattr("value")?)?,
            conversion: Decode::decode(d, &n.getattr("conversion")?)?,
            format_spec: Decode::decode(d, &n.getattr("format_spec")?)?,
        })
    }
}

impl Decode for ast::ExprJoinedStr {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            values: Decode::decode(d, &n.getattr("values")?)?,
        })
    }
}

impl Decode for ast::ExprConstant {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            value: Decode::decode(d, &n.getattr("value")?)?,
            kind: Decode::decode(d, &n.getattr("kind")?)?,
        })
    }
}

impl Decode for ast::ExprAttribute {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            value: Decode::decode(d, &n.getattr("value")?)?,
            attr: Decode::decode(d, &n.getattr("attr")?)?,
            ctx: Decode::decode(d, &n.getattr("ctx")?)?,
        })
    }
}

impl Decode for ast::ExprSubscript {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            value: Decode::decode(d, &n.getattr("value")?)?,
            slice: Decode::decode(d, &n.getattr("slice")?)?,
            ctx: Decode::decode(d, &n.getattr("ctx")?)?,
        })
    }
}

impl Decode for ast::ExprStarred {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            value: Decode::decode(d, &n.getattr("value")?)?,
            ctx: Decode::decode(d, &n.getattr("ctx")?)?,
        })
    }
}

impl Decode for ast::ExprName {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            id: Decode::decode(d, &n.getattr("id")?)?,
            ctx: Decode::decode(d, &n.getattr("ctx")?)?,
        })
    }
}

impl Decode for ast::ExprList {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            elts: Decode::decode(d, &n.getattr("elts")?)?,
            ctx: Decode::decode(d, &n.getattr("ctx")?)?,
        })
    }
}

impl Decode for ast::ExprTuple {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            elts: Decode::decode(d, &n.getattr("elts")?)?,
            ctx: Decode::decode(d, &n.getattr("ctx")?)?,
        })
    }
}

impl Decode for ast::ExprSlice {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            lower: Decode::decode(d, &n.getattr("lower")?)?,
            upper: Decode::decode(d, &n.getattr("upper")?)?,
            step: Decode::decode(d, &n.getattr("step")?)?,
        })
    }
}

impl Decode for ast::Comprehension {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            target: Decode::decode(d, &n.getattr("target")?)?,
            iter: Decode::decode(d, &n.getattr("iter")?)?,
            ifs: Decode::decode(d, &n.getattr("ifs")?)?,
            is_async: Decode::decode(d, &n.getattr("is_async")?)?,
        })
    }
}

impl Decode for ast::ExceptHandlerExceptHandler {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            type_: Decode::decode(d, &n.getattr("type")?)?,
            name: Decode::decode(d, &n.getattr("name")?)?,
            body: Decode::decode(d, &n.getattr("body")?)?,
        })
    }
}

impl Decode for ast::Arg {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            arg: Decode::decode(d, &n.getattr("arg")?)?,
            annotation: Decode::decode(d, &n.getattr("annotation")?)?,
            type_comment: Decode::decode(d, &n.getattr("type_comment")?)?,
        })
    }
}

impl Decode for ast::Keyword {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            arg: Decode::decode(d, &n.getattr("arg")?)?,
            value: Decode::decode(d, &n.getattr("value")?)?,
        })
    }
}

impl Decode for ast::Alias {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            name: Decode::decode(d, &n.getattr("name")?)?,
            asname: Decode::decode(d, &n.getattr("asname")?)?,
        })
    }
}

impl Decode for ast::WithItem {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            context_expr: Decode::decode(d, &n.getattr("context_expr")?)?,
            optional_vars: Decode::decode(d, &n.getattr("optional_vars")?)?,
        })
    }
}

impl Decode for ast::PatternMatchValue {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            value: Decode::decode(d, &n.getattr("value")?)?,
        })
    }
}

impl Decode for ast::PatternMatchSingleton {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            value: Decode::decode(d, &n.getattr("value")?)?,
        })
    }
}

impl Decode for ast::PatternMatchSequence {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            patterns: Decode::decode(d, &n.getattr("patterns")?)?,
        })
    }
}

impl Decode for ast::PatternMatchMapping {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            keys: Decode::decode(d, &n.getattr("keys")?)?,
            patterns: Decode::decode(d, &n.getattr("patterns")?)?,
            rest: Decode::decode(d, &n.getattr("rest")?)?,
        })
    }
}

impl Decode for ast::PatternMatchClass {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            cls: Decode::decode(d, &n.getattr("cls")?)?,
            patterns: Decode::decode(d, &n.getattr("patterns")?)?,
            kwd_attrs: Decode::decode(d, &n.getattr("kwd_attrs")?)?,
            kwd_patterns: Decode::decode(d, &n.getattr("kwd_patterns")?)?,
        })
    }
}

impl Decode for ast::PatternMatchStar {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            name: Decode::decode(d, &n.getattr("name")?)?,
        })
    }
}

impl Decode for ast::PatternMatchAs {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            pattern: Decode::decode(d, &n.getattr("pattern")?)?,
            name: Decode::decode(d, &n.getattr("name")?)?,
        })
    }
}

impl Decode for ast::PatternMatchOr {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            patterns: Decode::decode(d, &n.getattr("patterns")?)?,
        })
    }
}

impl Decode for ast::TypeIgnoreTypeIgnore {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            lineno: Decode::decode(d, &n.getattr("lineno")?)?,
            tag: Decode::decode(d, &n.getattr("tag")?)?,
        })
    }
}

impl Decode for ast::TypeParamTypeVar {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            name: Decode::decode(d, &n.getattr("name")?)?,
            bound: Decode::decode(d, &n.getattr("bound")?)?,
        })
    }
}

impl Decode for ast::TypeParamParamSpec {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            name: Decode::decode(d, &n.getattr("name")?)?,
        })
    }
}

impl Decode for ast::TypeParamTypeVarTuple {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self {
            range: d.range(n)?.into(),
            name: Decode::decode(d, &n.getattr("name")?)?,
        })
    }
}

impl Decode for ast::Arguments {
    fn decode(d: &mut Decoder, n: &Bound<'_, PyAny>) -> PyResult<Self> {
        let mut posonlyargs: Vec<ast::Arg> = Decode::decode(d,&n.getattr("posonlyargs")?)?;
        let args: Vec<ast::Arg> = Decode::decode(d,&n.getattr("args")?)?;
        let split = posonlyargs.len();
        posonlyargs.extend(args);
        let defaults: Vec<ast::Expr> = Decode::decode(d,&n.getattr("defaults")?)?;
        let default_start=posonlyargs.len().checked_sub(defaults.len()).ok_or_else(|| crate::errors::schema_error("too many parameter defaults"))?;
        let mut default_iter=defaults.into_iter();
        let mut positional: Vec<ast::ArgWithDefault> = posonlyargs.into_iter().enumerate().map(|(i,arg)| {
            let default=if i >= default_start { default_iter.next().map(Box::new) } else { None };
            ast::ArgWithDefault { range: arg.range.into(), def: arg, default }
        }).collect();
        let args=positional.split_off(split);
        let kwonlyargs: Vec<ast::Arg> = Decode::decode(d,&n.getattr("kwonlyargs")?)?;
        let kw_defaults: Vec<Option<Box<ast::Expr>>> = Decode::decode(d,&n.getattr("kw_defaults")?)?;
        if kwonlyargs.len()!=kw_defaults.len() { return Err(crate::errors::schema_error("keyword-default cardinality mismatch")); }
        Ok(Self {
            range: d.range(n)?.into(), posonlyargs: positional, args,
            vararg: Decode::decode(d,&n.getattr("vararg")?)?,
            kwarg: Decode::decode(d,&n.getattr("kwarg")?)?,
            kwonlyargs: kwonlyargs.into_iter().zip(kw_defaults).map(|(arg,default)| ast::ArgWithDefault { range: arg.range.into(), def: arg, default }).collect(),
        })
    }
}

impl Decode for ast::MatchCase {
    fn decode(d: &mut Decoder,n: &Bound<'_,PyAny>) -> PyResult<Self> {
        Ok(Self { range: d.range(n)?.into(), pattern: Decode::decode(d,&n.getattr("pattern")?)?, guard: Decode::decode(d,&n.getattr("guard")?)?, body: Decode::decode(d,&n.getattr("body")?)? })
    }
}
