"""Exact bounded decimal integers without changing interpreter-global limits."""

from astichi.artifacts.errors import CompiledTemplateFormatError
from astichi.artifacts.schema import MAX_ARTIFACT_BYTES


def integer_to_decimal(value: int) -> str:
    negative = value < 0
    magnitude = -value if negative else value
    if magnitude.bit_length() * 30103 // 100000 + 1 > MAX_ARTIFACT_BYTES:
        raise CompiledTemplateFormatError("integer exceeds artifact byte budget")
    if not magnitude:
        return "0"
    chunks = []
    while magnitude:
        magnitude, remainder = divmod(magnitude, 1_000_000_000)
        chunks.append(remainder)
    head = str(chunks.pop())
    return ("-" if negative else "") + head + "".join(f"{chunk:09d}" for chunk in reversed(chunks))


def decimal_to_integer(value: str) -> int:
    negative = value.startswith("-")
    digits = value[1:] if negative else value
    if not digits or len(digits) > MAX_ARTIFACT_BYTES or any(ch < "0" or ch > "9" for ch in digits):
        raise CompiledTemplateFormatError("invalid integer encoding")
    if (digits.startswith("0") and len(digits) != 1) or (negative and digits == "0"):
        raise CompiledTemplateFormatError("noncanonical integer encoding")
    result = 0
    first = len(digits) % 9 or 9
    result = int(digits[:first])
    for index in range(first, len(digits), 9):
        result = result * 1_000_000_000 + int(digits[index:index + 9])
    return -result if negative else result
