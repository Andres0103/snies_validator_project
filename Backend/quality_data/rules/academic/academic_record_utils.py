
import unicodedata
from typing import Any

from quality_data.context.data_record import DataRecord


def normalize_text(value: Any) -> str:
    if value is None:
        return ""

    text = str(value).strip().upper()
    text = unicodedata.normalize("NFKD", text)

    return "".join(
        char for char in text
        if not unicodedata.combining(char)
    )


def normalize_document(value: Any) -> str:
    if value is None:
        return ""

    if isinstance(value, float) and value.is_integer():
        return str(int(value))

    text = normalize_text(value)

    if text.endswith(".0") and text[:-2].isdigit():
        return text[:-2]

    return text


def normalize_numeric_code(value: Any) -> str:
    return normalize_document(value)


def get_value(record, *fields):
    """
    Obtiene el primer campo disponible entre varios nombres posibles.

    Ejemplo:
        get_value(record, "COD_PROGRAMA", "COD_SNIES", "PRO_CONSECUTIVO")
    """
    for field in fields:
        value = record.values.get(field)

        if value is not None:
            return value

    return None


def build_oracle_period(year: Any, semester: Any) -> str | None:
    try:
        year_value = float(str(year).strip())
        semester_value = float(str(semester).strip())

        if not year_value.is_integer():
            return None

        if not semester_value.is_integer():
            return None

        year_value = str(int(year_value))
        semester_value = str(int(semester_value))

    except (ValueError, TypeError, AttributeError):
        return None

    if len(year_value) != 4 or semester_value not in {"1", "2"}:
        return None

    return f"{year_value}-{semester_value}"


def build_comparison_period(year: Any, semester: Any) -> int | None:
    try:
        year_value = int(float(str(year).strip()))
        semester_value = abs(int(float(str(semester).strip())))
    except (ValueError, TypeError, AttributeError):
        return None

    if year_value < 1900 or semester_value not in (1, 2):
        return None

    return year_value * 10 + semester_value
