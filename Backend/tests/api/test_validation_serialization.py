
from types import SimpleNamespace

import api.services.validation_service as validation_service


def test_serialize_issue_returns_all_fields():
    issue = SimpleNamespace(
        sheet="ADMITIDOS",
        row=5,
        column_name="CODIGO_ESTUDIANTE",
        value=12345,
        message="El código no existe.",
        severity="error",
    )

    result = validation_service.serialize_issue(issue)

    assert result == {
        "hoja": "ADMITIDOS",
        "fila": 5,
        "columna": "CODIGO_ESTUDIANTE",
        "valor": "12345",
        "mensaje": "El código no existe.",
        "severidad": "error",
    }


def test_serialize_issue_preserves_none_value():
    issue = SimpleNamespace(
        sheet="ADMITIDOS",
        row=5,
        column_name="CODIGO_ESTUDIANTE",
        value=None,
        message="El campo es obligatorio.",
        severity="error",
    )

    result = validation_service.serialize_issue(issue)

    assert result["valor"] is None


def test_serialize_file_results_counts_errors_and_warnings():
    results = [
        SimpleNamespace(
            issues=[
                SimpleNamespace(severity="error"),
                SimpleNamespace(severity="error"),
                SimpleNamespace(severity="warning"),
                SimpleNamespace(severity="advertencia"),
                SimpleNamespace(severity="info"),
            ]
        )
    ]

    result = validation_service.serialize_file_results(
        filename="admitidos.xlsx",
        marked_filename="admitidos_marcado.xlsx",
        template_name="ADMITIDOS",
        results=results,
    )

    assert result == {
        "nombre_archivo": "admitidos.xlsx",
        "plantilla": "ADMITIDOS",
        "estado": "COMPLETADO",
        "archivo_marcado": "admitidos_marcado.xlsx",
        "total_errores": 2,
        "total_advertencias": 2,
    }


def test_serialize_file_results_counts_severity_case_insensitively():
    results = [
        SimpleNamespace(
            issues=[
                SimpleNamespace(severity="ERROR"),
                SimpleNamespace(severity="Warning"),
                SimpleNamespace(severity="ADVERTENCIA"),
            ]
        )
    ]

    result = validation_service.serialize_file_results(
        "archivo.xlsx",
        "archivo_marcado.xlsx",
        None,
        results,
    )

    assert result["total_errores"] == 1
    assert result["total_advertencias"] == 2
    assert result["plantilla"] is None


def test_serialize_file_results_handles_empty_results():
    result = validation_service.serialize_file_results(
        "archivo.xlsx",
        "archivo_marcado.xlsx",
        None,
        [],
    )

    assert result["total_errores"] == 0
    assert result["total_advertencias"] == 0
    assert result["estado"] == "COMPLETADO"
