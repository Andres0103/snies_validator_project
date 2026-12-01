import openpyxl
import pytest

import api.services.validation_service as validation_service

from types import SimpleNamespace

def test_process_validation_sync_continues_when_one_file_fails(
    monkeypatch,
    tmp_path,
):
    """Comprueba que un archivo fallido no detiene los demás."""

    validation_id = "test-validation"

    files = [
        {
            "nombre_archivo": "archivo_1.xlsx",
            "ruta": str(tmp_path / "archivo_1.xlsx"),
        },
        {
            "nombre_archivo": "archivo_2.xlsx",
            "ruta": str(tmp_path / "archivo_2.xlsx"),
        },
        {
            "nombre_archivo": "archivo_3.xlsx",
            "ruta": str(tmp_path / "archivo_3.xlsx"),
        },
    ]

    metadata = {
        "id": validation_id,
        "estado": "PENDIENTE",
        "archivos_rechazados": [],
    }

    manifest = {"archivos": files}

    saved_metadata = []
    processed_files = []

    # Simular la lectura de los archivos JSON.
    def mock_read_json(path):
        if path.name == "metadata.json":
            return metadata.copy()

        if path.name == "input.json":
            return manifest

        return None

    # Guardar una copia de cada actualización de metadatos.
    def mock_write_json(path, data):
        if path.name == "metadata.json":
            saved_metadata.append(data.copy())

    # Simular el procesamiento individual.
    def mock_process_excel_file(input_path, output_path):
        processed_files.append(input_path.name)

        if input_path.name == "archivo_2.xlsx":
            raise RuntimeError("Error simulado de procesamiento")

        return [], "PLANTILLA_PRUEBA"

    # Simular el resumen de cada archivo procesado.
    def mock_serialize_file_results(
        filename,
        marked_filename,
        template_name,
        results,
    ):
        return {
            "nombre_archivo": filename,
            "archivo_marcado": marked_filename,
            "plantilla": template_name,
            "total_errores": 0,
            "total_advertencias": 0,
        }

    # Simular el libro del reporte consolidado.
    class MockWorkbook:
        def save(self, path):
            path.write_text("reporte de prueba")

        def close(self):
            pass

    monkeypatch.setattr(
        validation_service,
        "get_validation_directory",
        lambda validation_id: tmp_path,
    )

    monkeypatch.setattr(
        validation_service,
        "read_json",
        mock_read_json,
    )

    monkeypatch.setattr(
        validation_service,
        "write_json",
        mock_write_json,
    )

    monkeypatch.setattr(
        validation_service,
        "process_excel_file",
        mock_process_excel_file,
    )

    monkeypatch.setattr(
        validation_service,
        "serialize_file_results",
        mock_serialize_file_results,
    )

    monkeypatch.setattr(
        validation_service,
        "build_post_hoc_report",
        lambda results: MockWorkbook(),
    )

    monkeypatch.setattr(
        validation_service,
        "current_datetime",
        lambda: "2026-01-01 12:00:00",
    )

    validation_service.process_validation_sync(validation_id)

    # Los tres archivos deben haber sido intentados.
    assert processed_files == [
        "archivo_1.xlsx",
        "archivo_2.xlsx",
        "archivo_3.xlsx",
    ]

    # Recuperar los metadatos de la última actualización.
    final_metadata = saved_metadata[-1]

    assert final_metadata["estado"] == "COMPLETADO_PARCIAL"
    assert final_metadata["progreso"] == 100
    assert final_metadata["total_archivos_procesados"] == 2
    assert final_metadata["total_archivos_fallidos"] == 1

    # Los archivos exitosos deben permanecer en el resumen.
    assert len(final_metadata["archivos"]) == 2

    # El archivo fallido debe quedar registrado.
    assert len(final_metadata["archivos_rechazados"]) == 1
    assert (
        final_metadata["archivos_rechazados"][0]["nombre_archivo"] == "archivo_2.xlsx"
    )

    # El reporte debe haberse generado.
    assert final_metadata["reporte_disponible"] is True
    assert (tmp_path / "reporte_validacion.xlsx").exists()

def test_process_validation_sync_fails_when_all_files_fail(
    monkeypatch,
    tmp_path,
):
    """Comprueba que la validación falla si ningún archivo se procesa."""

    validation_id = "test-validation"

    manifest = {
        "archivos": [
            {
                "nombre_archivo": "archivo_1.xlsx",
                "ruta": str(tmp_path / "archivo_1.xlsx"),
            },
            {
                "nombre_archivo": "archivo_2.xlsx",
                "ruta": str(tmp_path / "archivo_2.xlsx"),
            },
        ]
    }

    metadata = {
        "id": validation_id,
        "estado": "PENDIENTE",
        "archivos_rechazados": [],
    }

    saved_metadata = []

    def mock_read_json(path):
        if path.name == "metadata.json":
            return metadata.copy()

        if path.name == "input.json":
            return manifest

        return None

    def mock_write_json(path, data):
        if path.name == "metadata.json":
            saved_metadata.append(data.copy())

    def mock_process_excel_file(input_path, output_path):
        raise RuntimeError("Error simulado")

    def unexpected_report_generation(results):
        raise AssertionError("No debería generarse un reporte sin archivos procesados.")

    monkeypatch.setattr(
        validation_service,
        "get_validation_directory",
        lambda validation_id: tmp_path,
    )

    monkeypatch.setattr(
        validation_service,
        "read_json",
        mock_read_json,
    )

    monkeypatch.setattr(
        validation_service,
        "write_json",
        mock_write_json,
    )

    monkeypatch.setattr(
        validation_service,
        "process_excel_file",
        mock_process_excel_file,
    )

    monkeypatch.setattr(
        validation_service,
        "build_post_hoc_report",
        unexpected_report_generation,
    )

    monkeypatch.setattr(
        validation_service,
        "current_datetime",
        lambda: "2026-01-01 12:00:00",
    )

    validation_service.process_validation_sync(validation_id)

    final_metadata = saved_metadata[-1]

    assert final_metadata["estado"] == "FALLIDO"
    assert final_metadata["progreso"] == 100
    assert final_metadata["total_archivos_procesados"] == 0
    assert final_metadata["total_archivos_fallidos"] == 2
    assert final_metadata["archivos"] == []
    assert len(final_metadata["archivos_rechazados"]) == 2
    assert final_metadata["reporte_disponible"] is False

def test_process_validation_sync_completes_with_observations(
    monkeypatch,
    tmp_path,
):
    """Comprueba que los errores y advertencias SNIES no causan FALLIDO."""

    validation_id = "test-validation"

    manifest = {
        "archivos": [
            {
                "nombre_archivo": "archivo_1.xlsx",
                "ruta": str(tmp_path / "archivo_1.xlsx"),
            }
        ]
    }

    metadata = {
        "id": validation_id,
        "estado": "PENDIENTE",
        "archivos_rechazados": [],
    }

    saved_metadata = []
    report_generated = []

    def mock_read_json(path):
        if path.name == "metadata.json":
            return metadata.copy()

        if path.name == "input.json":
            return manifest

        return None

    def mock_write_json(path, data):
        if path.name == "metadata.json":
            saved_metadata.append(data.copy())

    def mock_process_excel_file(input_path, output_path):
        return [], "PLANTILLA_PRUEBA"

    def mock_serialize_file_results(
        filename,
        marked_filename,
        template_name,
        results,
    ):
        return {
            "nombre_archivo": filename,
            "archivo_marcado": marked_filename,
            "plantilla": template_name,
            "total_errores": 2,
            "total_advertencias": 1,
        }

    class MockWorkbook:
        def save(self, path):
            path.write_text("reporte de prueba")

        def close(self):
            pass

    def mock_build_report(results):
        report_generated.append(True)
        return MockWorkbook()

    monkeypatch.setattr(
        validation_service,
        "get_validation_directory",
        lambda validation_id: tmp_path,
    )
    monkeypatch.setattr(
        validation_service,
        "read_json",
        mock_read_json,
    )
    monkeypatch.setattr(
        validation_service,
        "write_json",
        mock_write_json,
    )
    monkeypatch.setattr(
        validation_service,
        "process_excel_file",
        mock_process_excel_file,
    )
    monkeypatch.setattr(
        validation_service,
        "serialize_file_results",
        mock_serialize_file_results,
    )
    monkeypatch.setattr(
        validation_service,
        "build_post_hoc_report",
        mock_build_report,
    )
    monkeypatch.setattr(
        validation_service,
        "current_datetime",
        lambda: "2026-01-01 12:00:00",
    )

    validation_service.process_validation_sync(validation_id)

    final_metadata = saved_metadata[-1]

    assert final_metadata["estado"] == "COMPLETADO_CON_OBSERVACIONES"
    assert final_metadata["progreso"] == 100
    assert final_metadata["total_archivos_procesados"] == 1
    assert final_metadata["total_archivos_fallidos"] == 0
    assert final_metadata["total_errores"] == 2
    assert final_metadata["total_advertencias"] == 1
    assert final_metadata["reporte_disponible"] is True
    assert report_generated == [True]

def test_process_validation_sync_completes_when_report_generation_fails(
    monkeypatch,
    tmp_path,
):
    """Comprueba que un fallo del reporte no invalida los archivos."""

    validation_id = "test-validation"

    manifest = {
        "archivos": [
            {
                "nombre_archivo": "archivo_1.xlsx",
                "ruta": str(tmp_path / "archivo_1.xlsx"),
            }
        ]
    }

    metadata = {
        "id": validation_id,
        "estado": "PENDIENTE",
        "archivos_rechazados": [],
    }

    saved_metadata = []

    def mock_read_json(path):
        if path.name == "metadata.json":
            return metadata.copy()
        if path.name == "input.json":
            return manifest
        return None

    def mock_write_json(path, data):
        if path.name == "metadata.json":
            saved_metadata.append(data.copy())

    def mock_process_excel_file(input_path, output_path):
        return [], "PLANTILLA_PRUEBA"

    def mock_serialize_file_results(
        filename,
        marked_filename,
        template_name,
        results,
    ):
        return {
            "nombre_archivo": filename,
            "archivo_marcado": marked_filename,
            "plantilla": template_name,
            "total_errores": 0,
            "total_advertencias": 0,
        }

    def mock_build_report(results):
        raise RuntimeError("Error simulado al generar el reporte")

    monkeypatch.setattr(
        validation_service,
        "get_validation_directory",
        lambda validation_id: tmp_path,
    )
    monkeypatch.setattr(validation_service, "read_json", mock_read_json)
    monkeypatch.setattr(validation_service, "write_json", mock_write_json)
    monkeypatch.setattr(
        validation_service,
        "process_excel_file",
        mock_process_excel_file,
    )
    monkeypatch.setattr(
        validation_service,
        "serialize_file_results",
        mock_serialize_file_results,
    )
    monkeypatch.setattr(
        validation_service,
        "build_post_hoc_report",
        mock_build_report,
    )
    monkeypatch.setattr(
        validation_service,
        "current_datetime",
        lambda: "2026-01-01 12:00:00",
    )

    validation_service.process_validation_sync(validation_id)

    final_metadata = saved_metadata[-1]

    assert final_metadata["estado"] == "COMPLETADO_CON_OBSERVACIONES"
    assert final_metadata["progreso"] == 100
    assert final_metadata["total_archivos_procesados"] == 1
    assert final_metadata["total_archivos_fallidos"] == 0
    assert final_metadata["reporte_disponible"] is False
    assert final_metadata["advertencia_reporte"] is not None
    assert "no fue posible generar el reporte" in (
        final_metadata["advertencia_reporte"]
    )
    assert len(final_metadata["archivos"]) == 1

def test_process_workbook_detects_single_template(monkeypatch):
    workbook = type(
        "MockWorkbook",
        (),
        {"sheetnames": ["Hoja1"]},
    )()

    expected_results = [object()]
    calls = {}

    def mock_detect_templates(sheetnames):
        calls["sheets"] = sheetnames
        return ["ADMITIDOS"]

    def mock_validate_workbook(workbook, template_name=None):
        calls["template"] = template_name
        return expected_results

    def mock_mark_workbook(workbook, results):
        calls["marked"] = results

    monkeypatch.setattr(
        validation_service,
        "detect_templates",
        mock_detect_templates,
    )
    monkeypatch.setattr(
        validation_service,
        "validate_workbook",
        mock_validate_workbook,
    )
    monkeypatch.setattr(
        validation_service,
        "mark_workbook",
        mock_mark_workbook,
    )

    results, template_name = validation_service.process_workbook(
        workbook
    )

    assert template_name == "ADMITIDOS"
    assert results is expected_results
    assert calls["sheets"] == ["Hoja1"]
    assert calls["template"] == "ADMITIDOS"
    assert calls["marked"] is expected_results

def test_process_workbook_passes_none_when_no_template_detected(
    monkeypatch,
):
    workbook = type(
        "MockWorkbook",
        (),
        {"sheetnames": ["HojaDesconocida"]},
    )()

    calls = {}

    monkeypatch.setattr(
        validation_service,
        "detect_templates",
        lambda sheetnames: [],
    )

    def mock_validate_workbook(workbook, template_name=None):
        calls["template"] = template_name
        return []

    monkeypatch.setattr(
        validation_service,
        "validate_workbook",
        mock_validate_workbook,
    )
    monkeypatch.setattr(
        validation_service,
        "mark_workbook",
        lambda workbook, results: None,
    )

    results, template_name = validation_service.process_workbook(
        workbook
    )

    assert template_name is None
    assert results == []
    assert calls["template"] is None

def test_process_workbook_passes_none_when_multiple_templates_detected(
    monkeypatch,
):
    workbook = type(
        "MockWorkbook",
        (),
        {"sheetnames": ["Hoja1", "Hoja2"]},
    )()

    calls = {}

    monkeypatch.setattr(
        validation_service,
        "detect_templates",
        lambda sheetnames: ["ADMITIDOS", "INSCRITOS"],
    )

    def mock_validate_workbook(workbook, template_name=None):
        calls["template"] = template_name
        return []

    monkeypatch.setattr(
        validation_service,
        "validate_workbook",
        mock_validate_workbook,
    )
    monkeypatch.setattr(
        validation_service,
        "mark_workbook",
        lambda workbook, results: None,
    )

    results, template_name = validation_service.process_workbook(
        workbook
    )

    assert template_name is None
    assert results == []
    assert calls["template"] is None

def test_process_excel_file_opens_processes_saves_and_closes(
    monkeypatch,
    tmp_path,
):
    input_path = tmp_path / "entrada.xlsx"
    output_path = tmp_path / "salida.xlsx"

    workbook = openpyxl.Workbook()
    calls = {"closed": False}

    original_close = workbook.close

    def mock_close():
        calls["closed"] = True
        original_close()

    monkeypatch.setattr(workbook, "close", mock_close)

    def mock_load_workbook(path, data_only=False):
        assert path == input_path
        assert data_only is False
        return workbook

    expected_results = [object()]

    def mock_process_workbook(received_workbook):
        assert received_workbook is workbook
        return expected_results, "ADMITIDOS"

    monkeypatch.setattr(
        validation_service.openpyxl,
        "load_workbook",
        mock_load_workbook,
    )
    monkeypatch.setattr(
        validation_service,
        "process_workbook",
        mock_process_workbook,
    )

    results, template_name = validation_service.process_excel_file(
        input_path,
        output_path,
    )

    assert results is expected_results
    assert template_name == "ADMITIDOS"
    assert output_path.exists()
    assert calls["closed"] is True

def test_process_excel_file_closes_workbook_when_processing_fails(
    monkeypatch,
    tmp_path,
):
    input_path = tmp_path / "entrada.xlsx"
    output_path = tmp_path / "salida.xlsx"

    workbook = openpyxl.Workbook()
    calls = {"closed": False}

    original_close = workbook.close

    def mock_close():
        calls["closed"] = True
        original_close()

    monkeypatch.setattr(workbook, "close", mock_close)

    monkeypatch.setattr(
        validation_service.openpyxl,
        "load_workbook",
        lambda path, data_only=False: workbook,
    )

    def mock_process_workbook(received_workbook):
        raise RuntimeError("Error durante el procesamiento")

    monkeypatch.setattr(
        validation_service,
        "process_workbook",
        mock_process_workbook,
    )

    with pytest.raises(RuntimeError, match="Error durante el procesamiento"):
        validation_service.process_excel_file(
            input_path,
            output_path,
        )

    assert calls["closed"] is True

def test_process_validation_sync_fails_when_directory_does_not_exist(
    monkeypatch,
):
    monkeypatch.setattr(
        validation_service,
        "get_validation_directory",
        lambda validation_id: None,
    )

    with pytest.raises(
        RuntimeError,
        match="No se encontró el directorio de validación.",
    ):
        validation_service.process_validation_sync("test-validation")


def test_process_validation_sync_fails_when_metadata_is_missing(
    monkeypatch,
    tmp_path,
):
    monkeypatch.setattr(
        validation_service,
        "get_validation_directory",
        lambda validation_id: tmp_path,
    )

    def fake_read_json(path):
        if path.name == "metadata.json":
            return None

        return {"archivos": []}

    monkeypatch.setattr(
        validation_service,
        "read_json",
        fake_read_json,
    )

    with pytest.raises(
        RuntimeError,
        match="No se encontró la información de la validación.",
    ):
        validation_service.process_validation_sync("test-validation")


def test_process_validation_sync_fails_when_manifest_is_missing(
    monkeypatch,
    tmp_path,
):
    monkeypatch.setattr(
        validation_service,
        "get_validation_directory",
        lambda validation_id: tmp_path,
    )

    def fake_read_json(path):
        if path.name == "metadata.json":
            return {"estado": "PENDIENTE"}

        return None

    monkeypatch.setattr(
        validation_service,
        "read_json",
        fake_read_json,
    )

    with pytest.raises(
        RuntimeError,
        match="No se encontró la información de la validación.",
    ):
        validation_service.process_validation_sync("test-validation")


def test_process_validation_sync_fails_when_manifest_has_no_files(
    monkeypatch,
    tmp_path,
):
    monkeypatch.setattr(
        validation_service,
        "get_validation_directory",
        lambda validation_id: tmp_path,
    )

    def fake_read_json(path):
        if path.name == "metadata.json":
            return {"estado": "PENDIENTE"}

        return {"archivos": []}

    monkeypatch.setattr(
        validation_service,
        "read_json",
        fake_read_json,
    )

    with pytest.raises(
        RuntimeError,
        match="La validación no contiene archivos para procesar.",
    ):
        validation_service.process_validation_sync("test-validation")


def test_process_validation_sync_collects_issues_from_all_sheets(
    monkeypatch,
    tmp_path,
):
    """Comprueba que las incidencias de todas las hojas se recopilen y serialicen."""

    validation_id = "test-validation"

    manifest = {
        "archivos": [
            {
                "nombre_archivo": "archivo_1.xlsx",
                "ruta": str(tmp_path / "archivo_1.xlsx"),
            }
        ]
    }

    metadata = {
        "id": validation_id,
        "estado": "PENDIENTE",
        "archivos_rechazados": [],
    }

    errors_saved = {}

    results = [
        SimpleNamespace(
            issues=[
                SimpleNamespace(
                    sheet="Hoja1",
                    row=2,
                    column_name="Código",
                    value=123,
                    message="Código inválido",
                    severity="error",
                ),
                SimpleNamespace(
                    sheet="Hoja1",
                    row=3,
                    column_name="Nombre",
                    value="",
                    message="Nombre obligatorio",
                    severity="warning",
                ),
            ]
        ),
        SimpleNamespace(
            issues=[
                SimpleNamespace(
                    sheet="Hoja2",
                    row=5,
                    column_name="Documento",
                    value=456,
                    message="Documento duplicado",
                    severity="error",
                )
            ]
        ),
    ]

    def mock_read_json(path):
        if path.name == "metadata.json":
            return metadata.copy()

        if path.name == "input.json":
            return manifest

        return None

    def mock_write_json(path, data):
        if path.name == "errores.json":
            errors_saved.update(data)

    def mock_process_excel_file(input_path, output_path):
        return results, "PLANTILLA_PRUEBA"

    class MockWorkbook:
        def save(self, path):
            path.write_text("reporte de prueba")

        def close(self):
            pass

    monkeypatch.setattr(
        validation_service,
        "get_validation_directory",
        lambda validation_id: tmp_path,
    )
    monkeypatch.setattr(
        validation_service,
        "read_json",
        mock_read_json,
    )
    monkeypatch.setattr(
        validation_service,
        "write_json",
        mock_write_json,
    )
    monkeypatch.setattr(
        validation_service,
        "process_excel_file",
        mock_process_excel_file,
    )
    monkeypatch.setattr(
        validation_service,
        "build_post_hoc_report",
        lambda all_results: MockWorkbook(),
    )
    monkeypatch.setattr(
        validation_service,
        "current_datetime",
        lambda: "2026-01-01 12:00:00",
    )

    validation_service.process_validation_sync(validation_id)

    assert errors_saved == {
        "items": [
            {
                "nombre_archivo": "archivo_1.xlsx",
                "hoja": "Hoja1",
                "fila": 2,
                "columna": "Código",
                "valor": "123",
                "mensaje": "Código inválido",
                "severidad": "error",
            },
            {
                "nombre_archivo": "archivo_1.xlsx",
                "hoja": "Hoja1",
                "fila": 3,
                "columna": "Nombre",
                "valor": "",
                "mensaje": "Nombre obligatorio",
                "severidad": "warning",
            },
            {
                "nombre_archivo": "archivo_1.xlsx",
                "hoja": "Hoja2",
                "fila": 5,
                "columna": "Documento",
                "valor": "456",
                "mensaje": "Documento duplicado",
                "severidad": "error",
            },
        ]
    }


def test_process_validation_sync_handles_marked_file_cleanup_failure(
    monkeypatch,
    tmp_path,
    caplog,
):
    """Comprueba que un fallo al eliminar el archivo marcado no detiene la validación."""

    validation_id = "test-validation"

    manifest = {
        "archivos": [
            {
                "nombre_archivo": "archivo_1.xlsx",
                "ruta": str(tmp_path / "archivo_1.xlsx"),
            }
        ]
    }

    metadata = {
        "id": validation_id,
        "estado": "PENDIENTE",
        "archivos_rechazados": [],
    }

    saved_metadata = []

    def mock_read_json(path):
        if path.name == "metadata.json":
            return metadata.copy()

        if path.name == "input.json":
            return manifest

        return None

    def mock_write_json(path, data):
        if path.name == "metadata.json":
            saved_metadata.append(data.copy())

    def mock_process_excel_file(input_path, output_path):
        raise RuntimeError("Error simulado durante el procesamiento")

    original_unlink = validation_service.Path.unlink

    def failing_unlink(path, *args, **kwargs):
        if path.name == "archivo_1_marcado.xlsx":
            raise OSError("Error simulado durante la eliminación")

        return original_unlink(path, *args, **kwargs)

    monkeypatch.setattr(
        validation_service,
        "get_validation_directory",
        lambda validation_id: tmp_path,
    )
    monkeypatch.setattr(
        validation_service,
        "read_json",
        mock_read_json,
    )
    monkeypatch.setattr(
        validation_service,
        "write_json",
        mock_write_json,
    )
    monkeypatch.setattr(
        validation_service,
        "process_excel_file",
        mock_process_excel_file,
    )
    monkeypatch.setattr(
        validation_service.Path,
        "unlink",
        failing_unlink,
    )
    monkeypatch.setattr(
        validation_service,
        "current_datetime",
        lambda: "2026-01-01 12:00:00",
    )

    validation_service.process_validation_sync(validation_id)

    final_metadata = saved_metadata[-1]

    assert final_metadata["estado"] == "FALLIDO"
    assert final_metadata["total_archivos_fallidos"] == 1
    assert final_metadata["total_archivos_procesados"] == 0

    assert final_metadata["archivos_rechazados"] == [
        {
            "nombre_archivo": "archivo_1.xlsx",
            "motivo": (
                "No fue posible procesar el archivo. "
                "Revisa los registros del servidor."
            ),
        }
    ]

    assert "Error procesando el archivo archivo_1.xlsx" in caplog.text
    assert (
        "No fue posible eliminar el archivo marcado de archivo_1.xlsx"
        in caplog.text
    )

def configure_report_generation_test(monkeypatch, tmp_path, workbook):
    """Configura el entorno común para probar la generación del reporte."""

    validation_id = "test-validation"

    manifest = {
        "archivos": [
            {
                "nombre_archivo": "archivo_1.xlsx",
                "ruta": str(tmp_path / "archivo_1.xlsx"),
            }
        ]
    }

    metadata = {
        "id": validation_id,
        "estado": "PENDIENTE",
        "archivos_rechazados": [],
    }

    saved_metadata = []

    def mock_read_json(path):
        if path.name == "metadata.json":
            return metadata.copy()

        if path.name == "input.json":
            return manifest

        return None

    def mock_write_json(path, data):
        if path.name == "metadata.json":
            saved_metadata.append(data.copy())

    def mock_process_excel_file(input_path, output_path):
        return [], "PLANTILLA_PRUEBA"

    def mock_serialize_file_results(
        filename,
        marked_filename,
        template_name,
        results,
    ):
        return {
            "nombre_archivo": filename,
            "archivo_marcado": marked_filename,
            "plantilla": template_name,
            "total_errores": 0,
            "total_advertencias": 0,
        }

    monkeypatch.setattr(
        validation_service,
        "get_validation_directory",
        lambda validation_id: tmp_path,
    )
    monkeypatch.setattr(
        validation_service,
        "read_json",
        mock_read_json,
    )
    monkeypatch.setattr(
        validation_service,
        "write_json",
        mock_write_json,
    )
    monkeypatch.setattr(
        validation_service,
        "process_excel_file",
        mock_process_excel_file,
    )
    monkeypatch.setattr(
        validation_service,
        "serialize_file_results",
        mock_serialize_file_results,
    )
    monkeypatch.setattr(
        validation_service,
        "build_post_hoc_report",
        lambda results: workbook,
    )
    monkeypatch.setattr(
        validation_service,
        "current_datetime",
        lambda: "2026-01-01 12:00:00",
    )

    return saved_metadata

def test_process_validation_sync_handles_report_cleanup_failure(
    monkeypatch,
    tmp_path,
    caplog,
):
    """Comprueba que un fallo al eliminar el reporte no interrumpe la validación."""

    class MockWorkbook:
        def save(self, path):
            raise RuntimeError("Error simulado al guardar el reporte")

        def close(self):
            self.closed = True

    workbook = MockWorkbook()
    workbook.closed = False

    saved_metadata = configure_report_generation_test(
        monkeypatch,
        tmp_path,
        workbook,
    )

    original_unlink = validation_service.Path.unlink

    def failing_unlink(path, *args, **kwargs):
        if path.name == "reporte_validacion.xlsx":
            raise OSError("Error simulado al eliminar el reporte")

        return original_unlink(path, *args, **kwargs)

    monkeypatch.setattr(
        validation_service.Path,
        "unlink",
        failing_unlink,
    )

    validation_service.process_validation_sync("test-validation")

    final_metadata = saved_metadata[-1]

    assert final_metadata["estado"] == "COMPLETADO_CON_OBSERVACIONES"
    assert final_metadata["reporte_disponible"] is False
    assert final_metadata["advertencia_reporte"] is not None

    assert workbook.closed is True

    assert (
        "No fue posible eliminar el reporte incompleto de la validación "
        "test-validation"
    ) in caplog.text

def test_process_validation_sync_handles_report_workbook_close_failure(
    monkeypatch,
    tmp_path,
    caplog,
):
    """Comprueba que un fallo al cerrar el libro no interrumpe la validación."""

    class MockWorkbook:
        def save(self, path):
            pass

        def close(self):
            raise RuntimeError("Error simulado al cerrar el libro")

    workbook = MockWorkbook()

    saved_metadata = configure_report_generation_test(
        monkeypatch,
        tmp_path,
        workbook,
    )

    validation_service.process_validation_sync("test-validation")

    final_metadata = saved_metadata[-1]

    assert final_metadata["estado"] == "COMPLETADO"
    assert final_metadata["reporte_disponible"] is True

    assert (
        "No fue posible cerrar el libro del reporte de la validación "
        "test-validation"
    ) in caplog.text