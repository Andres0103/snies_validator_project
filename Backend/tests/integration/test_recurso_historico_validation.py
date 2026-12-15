from openpyxl import Workbook

from validators.post_hoc_validator import validate_workbook


MAIN_HEADERS = [
    "IES",
    "AÑO",
    "SEMESTRE",
    "NUM_BIBLIOTECAS",
    "NUM_VOLUMENES_PROPIOS",
    "NUM_TITULOS_PUBLIC_PERIODICAS",
    "NUM_BASE_DATOS_ESPECIALIZADAS",
    "TIENE_ALIANZA_OTRAS_BIBLIOTECA",
    "TIENE_BIBLIOTECA_DIGITAL",
    "NUM_REFERENCIAS_ELECTRONICAS",
    "NUM_LIBROS_ELECTRONICOS",
    "NUM_TITULOS_ADQUIRIDOS",
    "NUM_VOLUMENES_ADQUIRIDOS",
    "NUM_TITULOS_PROPIOS",
]

CHILD_HEADERS = [
    "IES",
    "AÑO",
    "SEMESTRE",
    "NUM_VOLUMENES_PROPIOS",
    "NUM_TITULOS_PUBLIC_PERIODICAS",
    "CODIGO_MARES_PROGRAMA_ACADEMICO",
    "PROGRAMA_ACADEMICO",
]


def create_recurso_historico_workbook(
    num_bibliotecas=2,
    num_volumenes=100,
    alianza="S",
    biblioteca_digital="N",
):
    workbook = Workbook()

    main = workbook.active
    main.title = "RECURSO_HISTORICO"

    main.append(MAIN_HEADERS)

    main.append([
        "1201",
        2026,
        2,
        num_bibliotecas,
        num_volumenes,
        20,
        5,
        alianza,
        biblioteca_digital,
        1000,
        500,
        50,
        100,
        30,
    ])

    child = workbook.create_sheet(
        "RECURSO_HISTORICO_VOLUM_PUBLIC"
    )

    child.append(CHILD_HEADERS)

    child.append([
        "1201",
        2026,
        2,
        40,
        10,
        "12345",
        "Administración de Empresas",
    ])

    return workbook


def get_sheet_result(results, sheet_name):
    return next(
        result
        for result in results
        if result.sheet_name == sheet_name
    )


def test_recurso_historico_valid_workbook_has_no_field_errors():

    workbook = create_recurso_historico_workbook()

    results = validate_workbook(
        workbook,
        template_name="RECURSO_HISTORICO",
    )

    main_result = get_sheet_result(
        results,
        "RECURSO_HISTORICO",
    )

    child_result = get_sheet_result(
        results,
        "RECURSO_HISTORICO_VOLUM_PUBLIC",
    )

    assert not main_result.issues
    assert not child_result.issues


def test_recurso_historico_rejects_negative_library_count():

    workbook = create_recurso_historico_workbook(
        num_bibliotecas=-2
    )

    results = validate_workbook(
        workbook,
        template_name="RECURSO_HISTORICO",
    )

    main_result = get_sheet_result(
        results,
        "RECURSO_HISTORICO",
    )

    assert any(
        issue.column_name == "NUM_BIBLIOTECAS"
        and issue.severity == "error"
        for issue in main_result.issues
    )


def test_recurso_historico_rejects_negative_volumes():

    workbook = create_recurso_historico_workbook(
        num_volumenes=-10
    )

    results = validate_workbook(
        workbook,
        template_name="RECURSO_HISTORICO",
    )

    main_result = get_sheet_result(
        results,
        "RECURSO_HISTORICO",
    )

    assert any(
        issue.column_name == "NUM_VOLUMENES_PROPIOS"
        and issue.severity == "error"
        for issue in main_result.issues
    )


def test_recurso_historico_rejects_invalid_library_alliance():

    workbook = create_recurso_historico_workbook(
        alianza="X"
    )

    results = validate_workbook(
        workbook,
        template_name="RECURSO_HISTORICO",
    )

    main_result = get_sheet_result(
        results,
        "RECURSO_HISTORICO",
    )

    assert any(
        issue.column_name == "TIENE_ALIANZA_OTRAS_BIBLIOTECA"
        and issue.severity == "error"
        for issue in main_result.issues
    )


def test_recurso_historico_rejects_invalid_digital_library_value():

    workbook = create_recurso_historico_workbook(
        biblioteca_digital="X"
    )

    results = validate_workbook(
        workbook,
        template_name="RECURSO_HISTORICO",
    )

    main_result = get_sheet_result(
        results,
        "RECURSO_HISTORICO",
    )

    assert any(
        issue.column_name == "TIENE_BIBLIOTECA_DIGITAL"
        and issue.severity == "error"
        for issue in main_result.issues
    )