
import pytest
from openpyxl.worksheet.datavalidation import DataValidation

from excel.excel_validation_builder import (
    _truncate,
    _build_input_message,
    _build_error_text,
    build_list_validation,
    build_type_validation,
    build_business_rule_validation,
    build_date_after_column_validation,
)
from rules.general_model import (
    AllowedValue,
    ConditionalRequirement,
    DataType,
    ValidationRule,
)


def make_rule(**kwargs):
    defaults = {
        "column_name": "NUM_DOCUMENTO",
        "datatype": DataType.TEXT,
    }
    defaults.update(kwargs)
    return ValidationRule(**defaults)


# ---------------------------------------------------------
# TRUNCAMIENTO DE MENSAJES
# ---------------------------------------------------------

def test_truncate_returns_original_text_when_within_limit():
    assert _truncate("Mensaje corto", 20) == "Mensaje corto"


def test_truncate_limits_text_and_adds_ellipsis():
    result = _truncate("A" * 300)

    assert len(result) == 255
    assert result.endswith("…")


def test_truncate_removes_trailing_spaces_before_ellipsis():
    result = _truncate("ABCDEF   ", 5)

    assert result == "ABCD…"


# ---------------------------------------------------------
# MENSAJES DE AYUDA
# ---------------------------------------------------------

def test_build_input_message_includes_required_and_description():
    rule = make_rule(
        required=True,
        description="Ingrese el número del documento.",
    )

    title, body = _build_input_message(rule)

    assert title == "NUM_DOCUMENTO"
    assert "Ingrese el número del documento." in body
    assert "Campo obligatorio." in body


def test_build_input_message_includes_conditional_requirement():
    rule = make_rule(
        conditional_requirement=ConditionalRequirement(
            raw_text="Obligatorio para estudiantes extranjeros"
        )
    )

    _, body = _build_input_message(rule)

    assert "Obligatorio para estudiantes extranjeros." in body


def test_build_input_message_exact_length_has_priority():
    rule = make_rule(
        exact_length=10,
        min_length=5,
        max_length=20,
    )

    _, body = _build_input_message(rule)

    assert "exactamente 10 caracteres" in body
    assert "Mínimo" not in body
    assert "Máximo" not in body


def test_build_input_message_includes_minimum_and_maximum():
    rule = make_rule(
        min_length=3,
        max_length=15,
    )

    _, body = _build_input_message(rule)

    assert "Mínimo 3 caracteres." in body
    assert "Máximo 15 caracteres." in body


def test_build_input_message_includes_date_formats():
    rule = make_rule(
        date_formats=["DD/MM/AAAA", "AAAA-MM-DD"]
    )

    _, body = _build_input_message(rule)

    assert "DD/MM/AAAA o AAAA-MM-DD" in body


def test_build_input_message_includes_allowed_values():
    rule = make_rule(
        allowed_values=[
            AllowedValue(code="CC", label="Cédula"),
            AllowedValue(code="CE", label="Extranjería"),
        ]
    )

    _, body = _build_input_message(rule)

    assert "CC Cédula" in body
    assert "CE Extranjería" in body


def test_build_input_message_uses_helper_sheet_for_long_catalog():
    rule = make_rule(
        allowed_values=[
            AllowedValue(
                code=f"CODIGO_{i}",
                label="DESCRIPCION_MUY_LARGA_" * 3,
            )
            for i in range(10)
        ]
    )

    _, body = _build_input_message(rule)

    assert "_Listas_Auxiliares" in body
    assert len(body) <= 255


# ---------------------------------------------------------
# VALIDACIÓN DE LISTAS
# ---------------------------------------------------------

def test_build_list_validation_configures_dropdown():
    rule = make_rule(required=True)

    dv = build_list_validation(rule, "Lista_NUM_DOCUMENTO")

    assert isinstance(dv, DataValidation)
    assert dv.type == "list"
    assert dv.formula1 == "=Lista_NUM_DOCUMENTO"
    assert dv.allow_blank is False
    assert dv.showDropDown is False
    assert dv.showErrorMessage is True
    assert dv.errorTitle == "Valor no permitido"
    assert dv.showInputMessage is True


def test_build_list_validation_allows_blank_when_not_required():
    rule = make_rule(required=False)

    dv = build_list_validation(rule, "Lista_DOCUMENTO")

    assert dv.allow_blank is True


# ---------------------------------------------------------
# VALIDACIONES POR TIPO DE DATO
# ---------------------------------------------------------

@pytest.mark.parametrize(
    ("datatype", "expected_formula"),
    [
        (
            DataType.INTEGER,
            "=IFERROR(AND(ISNUMBER(B2),MOD(B2,1)=0),FALSE)",
        ),
        (
            DataType.DECIMAL,
            "=ISNUMBER(B2)",
        ),
        (
            DataType.DATE,
            "=ISNUMBER(B2)",
        ),
    ],
)
def test_build_type_validation_for_numeric_and_date_types(
    datatype,
    expected_formula,
):
    rule = make_rule(datatype=datatype, required=True)

    dv = build_type_validation(rule, "B")

    assert isinstance(dv, DataValidation)
    assert dv.type == "custom"
    assert dv.formula1 == expected_formula
    assert dv.allow_blank is False


def test_build_type_validation_exact_text_length():
    rule = make_rule(
        datatype=DataType.TEXT,
        exact_length=12,
    )

    dv = build_type_validation(rule)

    assert dv.type == "textLength"
    assert dv.operator == "equal"
    assert dv.formula1 == "12"


def test_build_type_validation_minimum_and_maximum_text_length():
    rule = make_rule(
        datatype=DataType.TEXT,
        min_length=3,
        max_length=20,
    )

    dv = build_type_validation(rule)

    assert dv.type == "textLength"
    assert dv.operator == "between"
    assert dv.formula1 == "3"
    assert dv.formula2 == "20"


def test_build_type_validation_only_maximum_text_length():
    rule = make_rule(
        datatype=DataType.TEXT,
        max_length=30,
    )

    dv = build_type_validation(rule)

    assert dv.type == "textLength"
    assert dv.operator == "lessThanOrEqual"
    assert dv.formula1 == "30"


def test_build_type_validation_only_minimum_text_length():
    rule = make_rule(
        datatype=DataType.TEXT,
        min_length=5,
    )

    dv = build_type_validation(rule)

    assert dv.type == "textLength"
    assert dv.operator == "greaterThanOrEqual"
    assert dv.formula1 == "5"


def test_build_type_validation_unknown_type_returns_none():
    rule = make_rule(datatype=DataType.UNKNOWN)

    assert build_type_validation(rule) is None


# ---------------------------------------------------------
# MENSAJES DE ERROR
# ---------------------------------------------------------

@pytest.mark.parametrize(
    ("rule", "expected"),
    [
        (
            make_rule(datatype=DataType.INTEGER),
            "número entero",
        ),
        (
            make_rule(datatype=DataType.DECIMAL),
            "valor numérico",
        ),
        (
            make_rule(datatype=DataType.DATE),
            "DD-MM-AAAA",
        ),
        (
            make_rule(
                datatype=DataType.DATE,
                date_formats=["AAAA-MM-DD"],
            ),
            "AAAA-MM-DD",
        ),
        (
            make_rule(
                datatype=DataType.TEXT,
                exact_length=8,
            ),
            "exactamente 8 caracteres",
        ),
        (
            make_rule(
                datatype=DataType.TEXT,
                min_length=2,
                max_length=10,
            ),
            "entre 2 y 10 caracteres",
        ),
        (
            make_rule(
                datatype=DataType.TEXT,
                min_length=4,
            ),
            "al menos 4 caracteres",
        ),
        (
            make_rule(
                datatype=DataType.TEXT,
                max_length=12,
            ),
            "no debe superar 12 caracteres",
        ),
    ],
)
def test_build_error_text_returns_message_for_rule(rule, expected):
    assert expected in _build_error_text(rule)


# ---------------------------------------------------------
# REGLAS DE NEGOCIO
# ---------------------------------------------------------

def test_business_rule_date_within_past_years():
    dv = build_business_rule_validation(
        "date_within_past_years",
        {"years": 50},
        "B",
    )

    assert dv.type == "date"
    assert dv.operator == "between"
    assert dv.formula1 == "=EDATE(TODAY(),-50*12)"
    assert dv.formula2 == "=TODAY()"


def test_business_rule_non_negative():
    dv = build_business_rule_validation(
        "non_negative",
        {},
        "C",
    )

    assert dv.type == "decimal"
    assert dv.operator == "greaterThanOrEqual"
    assert dv.formula1 == "0"


def test_business_rule_non_negative_with_min_length():
    dv = build_business_rule_validation(
        "non_negative_with_min_length",
        {"min_length": 3},
        "D",
    )

    assert dv.type == "custom"
    assert "LEN(D2)>=3" in dv.formula1
    assert "VALUE(D2)>=0" in dv.formula1


def test_business_rule_email_format():
    dv = build_business_rule_validation(
        "email_format",
        {},
        "E",
    )

    assert dv.type == "custom"
    assert "FIND" in dv.formula1
    assert "SEARCH" in dv.formula1
    assert "E2" in dv.formula1


def test_business_rule_date_after_column_returns_none():
    result = build_business_rule_validation(
        "date_after_column",
        {},
        "F",
    )

    assert result is None


def test_business_rule_unknown_kind_returns_none():
    result = build_business_rule_validation(
        "unknown_rule",
        {},
        "A",
    )

    assert result is None


def test_business_rule_uses_rule_description_in_prompt():
    rule = make_rule(
        description="Ingrese un valor positivo."
    )

    dv = build_business_rule_validation(
        "non_negative",
        {"message": "No se permiten negativos."},
        "G",
        rule,
    )

    assert dv.promptTitle == "NUM_DOCUMENTO"
    assert "Ingrese un valor positivo." in dv.prompt
    assert "No se permiten negativos." in dv.prompt


def test_business_rule_uses_default_title_without_rule():
    dv = build_business_rule_validation(
        "non_negative",
        {},
        "A",
    )

    assert dv.promptTitle == "Regla de negocio"


# ---------------------------------------------------------
# COMPARACIÓN DE FECHAS ENTRE COLUMNAS
# ---------------------------------------------------------

def test_date_after_column_allows_equal_dates_by_default():
    dv = build_date_after_column_validation(
        "C",
        "B",
        "FECHA_INICIO",
    )

    assert dv.type == "custom"
    assert "C2>=B2" in dv.formula1
    assert dv.allow_blank is True
    assert "igual o posterior" in dv.prompt
    assert "igual o posterior" in dv.error


def test_date_after_column_strict_requires_later_date():
    dv = build_date_after_column_validation(
        "C",
        "B",
        "FECHA_INICIO",
        strict=True,
    )

    assert "C2>B2" in dv.formula1
    assert "posterior" in dv.prompt
    assert "igual o posterior" not in dv.error


def test_date_after_column_without_name_uses_default_prompt():
    dv = build_date_after_column_validation(
        "D",
        "C",
    )

    assert "fecha de inicio" in dv.prompt

def test_build_error_text_returns_generic_message_without_constraints():
    rule = make_rule(
        column_name="OBSERVACIONES",
        datatype=DataType.TEXT,
    )

    result = _build_error_text(rule)

    assert result == "Valor inválido para 'OBSERVACIONES'."