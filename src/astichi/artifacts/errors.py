"""Actionable failures at the compiled-template boundary."""


class CompiledTemplateError(ValueError):
    """A compiled template cannot be exported or restored."""


class CompiledTemplateFormatError(CompiledTemplateError):
    """Malformed, corrupt or unsupported structural data."""


class CompiledTemplateCompatibilityError(CompiledTemplateError):
    """Regeneration with the compatible interpreter/codec tuple is needed."""


class CompiledTemplateBackendError(CompiledTemplateError):
    """The selected backend lacks the required structural capability."""
