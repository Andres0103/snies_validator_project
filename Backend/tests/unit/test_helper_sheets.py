
import pytest
from openpyxl import Workbook
from openpyxl.workbook.defined_name import DefinedName

from excel.helper_sheets import (
    HELPER_SHEET_NAME,
    build_helper_sheet,
    _safe_defined_name,
)
from rules.general_model import (
    AllowedValue,
    ValidationRule,
    DataType,
)


def make_rule(column_name, allowed_values):
    return ValidationRule(
        column_name=column_name,
        datatype=DataType.TEXT,
        allowed_values=[
            AllowedValue(code=code, label=label)
            for code, label in allowed_values
        ],
    )


def test_build_helper_sheet_creates_hidden_sheet():
    workbook = Workbook()

    rules = [
        make_rule(
            "TIPO_DOCUMENTO",
            [
                ("CC", "Cédula de ciudadanía"),
                ("CE", "Cédula de extranjería"),
            ],
        )
    ]

    result = build_helper_sheet(workbook, rules)

    assert HELPER_SHEET_NAME in workbook.sheetnames

    helper_ws = workbook[HELPER_SHEET_NAME]

    assert helper_ws.sheet_state == "hidden"
    assert result["TIPO_DOCUMENTO"] == "Lista_TIPO_DOCUMENTO"


def test_build_helper_sheet_writes_catalog_codes_and_labels():
    workbook = Workbook()

    rules = [
        make_rule(
            "TIPO_DOCUMENTO",
            [
                ("CC", "Cédula de ciudadanía"),
                ("CE", "Cédula de extranjería"),
            ],
        )
    ]

    build_helper_sheet(workbook, rules)

    helper_ws = workbook[HELPER_SHEET_NAME]

    assert helper_ws["A1"].value == "TIPO_DOCUMENTO (código)"
    assert helper_ws["B1"].value == "Descripción"

    assert helper_ws["A2"].value == "CC"
    assert helper_ws["B2"].value == "Cédula de ciudadanía"

    assert helper_ws["A3"].value == "CE"
    assert helper_ws["B3"].value == "Cédula de extranjería"


def test_build_helper_sheet_creates_defined_name():
    workbook = Workbook()

    rules = [
        make_rule(
            "TIPO_DOCUMENTO",
            [
                ("CC", "Cédula"),
                ("CE", "Extranjería"),
            ],
        )
    ]

    result = build_helper_sheet(workbook, rules)

    defined_name = result["TIPO_DOCUMENTO"]

    assert defined_name in workbook.defined_names

    reference = workbook.defined_names[defined_name].attr_text

    assert reference == (
        "'_Listas_Auxiliares'!$A$2:$A$3"
    )


def test_build_helper_sheet_does_not_create_catalog_for_empty_values():
    workbook = Workbook()

    rules = [
        make_rule("TIPO_DOCUMENTO", [])
    ]

    result = build_helper_sheet(workbook, rules)

    assert result == {}

    helper_ws = workbook[HELPER_SHEET_NAME]

    assert helper_ws.sheet_state == "hidden"
    assert helper_ws.max_row == 1


def test_build_helper_sheet_rejects_different_catalogs_for_same_column():
    workbook = Workbook()

    rules = [
        make_rule(
            "TIPO_DOCUMENTO",
            [
                ("CC", "Cédula"),
            ],
        ),
        make_rule(
            "TIPO_DOCUMENTO",
            [
                ("CE", "Extranjería"),
            ],
        ),
    ]

    with pytest.raises(ValueError, match="catálogos diferentes"):
        build_helper_sheet(workbook, rules)


def test_build_helper_sheet_accepts_identical_catalogs_for_same_column():
    workbook = Workbook()

    catalog = [
        ("CC", "Cédula"),
        ("CE", "Extranjería"),
    ]

    rules = [
        make_rule("TIPO_DOCUMENTO", catalog),
        make_rule("TIPO_DOCUMENTO", catalog),
    ]

    result = build_helper_sheet(workbook, rules)

    assert "TIPO_DOCUMENTO" in result


def test_build_helper_sheet_removes_previous_catalogs():
    workbook = Workbook()

    helper_ws = workbook.create_sheet(HELPER_SHEET_NAME)
    helper_ws["A1"] = "CATALOGO_ANTERIOR"
    helper_ws["A2"] = "VALOR_ANTERIOR"

    workbook.defined_names.add(
        DefinedName(
            "Lista_ANTERIOR",
            attr_text="'_Listas_Auxiliares'!$A$2:$A$2",
        )
    )

    workbook.defined_names.add(
        DefinedName(
            "Nombre_Externo",
            attr_text="'Hoja1'!$A$1:$A$2",
        )
    )

    rules = [
        make_rule(
            "TIPO_DOCUMENTO",
            [
                ("CC", "Cédula"),
            ],
        )
    ]

    build_helper_sheet(workbook, rules)

    helper_ws = workbook[HELPER_SHEET_NAME]

    assert helper_ws["A1"].value == "TIPO_DOCUMENTO (código)"
    assert helper_ws["A2"].value == "CC"

    assert "Lista_ANTERIOR" not in workbook.defined_names
    assert "Nombre_Externo" in workbook.defined_names


def test_build_helper_sheet_generates_unique_names():
    workbook = Workbook()

    rules = [
        make_rule("TIPO-DOCUMENTO", [("1", "Cédula")]),
        make_rule("TIPO DOCUMENTO", [("2", "Pasaporte")]),
    ]

    result = build_helper_sheet(workbook, rules)

    first_name = result["TIPO-DOCUMENTO"]
    second_name = result["TIPO DOCUMENTO"]

    assert first_name != second_name
    assert first_name in workbook.defined_names
    assert second_name in workbook.defined_names

@pytest.mark.parametrize(
    ("column_name", "expected"),
    [
        ("123_PROGRAMA", "Lista__123_PROGRAMA"),
        ("", "Lista__"),
    ],
)
def test_safe_defined_name_handles_empty_or_numeric_start(
    column_name,
    expected,
):
    used_names = set()

    result = _safe_defined_name(
        column_name,
        used_names,
    )

    assert result == expected
    assert result.upper() in used_names