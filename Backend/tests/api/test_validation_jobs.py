import asyncio
from io import BytesIO

import logging

import pytest
from fastapi import HTTPException, UploadFile

import api.services.validation_service as validation_service


def test_process_validation_job_completes_successfully(monkeypatch):
    """Comprueba que la tarea termina cuando el procesamiento es exitoso."""

    async def mock_run_in_threadpool(func, validation_id):
        return None

    monkeypatch.setattr(
        validation_service,
        "run_in_threadpool",
        mock_run_in_threadpool,
    )

    monkeypatch.setattr(
        validation_service,
        "get_validation",
        lambda validation_id: {"estado": "COMPLETADO"},
    )

    asyncio.run(validation_service.process_validation_job("test-id"))


def test_process_validation_job_marks_failure(monkeypatch, tmp_path):
    """Comprueba que un error de procesamiento deja la validación en FALLIDO."""

    async def mock_run_in_threadpool(func, validation_id):
        raise RuntimeError("Error simulado durante el procesamiento")

    metadata = {
        "id": "test-id",
        "estado": "PROCESANDO",
        "progreso": 50,
    }

    saved_metadata = {}

    monkeypatch.setattr(
        validation_service,
        "run_in_threadpool",
        mock_run_in_threadpool,
    )

    monkeypatch.setattr(
        validation_service,
        "get_validation_directory",
        lambda validation_id: tmp_path,
    )

    monkeypatch.setattr(
        validation_service,
        "read_json",
        lambda path: metadata.copy(),
    )

    def mock_write_json(path, data):
        saved_metadata.update(data)

    monkeypatch.setattr(
        validation_service,
        "write_json",
        mock_write_json,
    )

    asyncio.run(validation_service.process_validation_job("test-id"))

    assert saved_metadata["estado"] == "FALLIDO"
    assert saved_metadata["progreso"] == 100
    assert saved_metadata["mensaje"] == ("Error interno durante la validación.")
    assert saved_metadata["reporte_disponible"] is False


def test_process_validation_job_handles_metadata_write_failure(
    monkeypatch,
    tmp_path,
    caplog,
):
    """Comprueba que un fallo al guardar los metadatos no se propaga."""

    async def mock_run_in_threadpool(func, validation_id):
        raise RuntimeError("Error simulado durante el procesamiento")

    monkeypatch.setattr(
        validation_service,
        "run_in_threadpool",
        mock_run_in_threadpool,
    )

    monkeypatch.setattr(
        validation_service,
        "get_validation_directory",
        lambda validation_id: tmp_path,
    )

    monkeypatch.setattr(
        validation_service,
        "read_json",
        lambda path: {"id": "test-id", "estado": "PROCESANDO"},
    )

    def mock_write_json(path, data):
        raise OSError("Error simulado al guardar metadatos")

    monkeypatch.setattr(
        validation_service,
        "write_json",
        mock_write_json,
    )

    with caplog.at_level(logging.ERROR):
        asyncio.run(validation_service.process_validation_job("test-id"))

    assert "No fue posible actualizar el estado de fallo" in caplog.text


def test_create_validation_job_rejects_empty_uploads(
    monkeypatch,
    tmp_path,
):
    monkeypatch.setattr(
        validation_service,
        "STORAGE_DIR",
        tmp_path,
    )

    with pytest.raises(HTTPException) as exc:
        asyncio.run(validation_service.create_validation_job([]))

    assert exc.value.status_code == 400
    assert exc.value.detail == "Debes seleccionar al menos un archivo."


def test_create_validation_job_rejects_invalid_extensions(
    monkeypatch,
    tmp_path,
):
    monkeypatch.setattr(
        validation_service,
        "STORAGE_DIR",
        tmp_path,
    )

    upload = UploadFile(
        filename="datos.csv",
        file=BytesIO(b"contenido de prueba"),
    )

    with pytest.raises(HTTPException) as exc:
        asyncio.run(validation_service.create_validation_job([upload]))

    assert exc.value.status_code == 400
    assert exc.value.detail["mensaje"] == ("No hay archivos válidos para procesar.")
    assert len(exc.value.detail["archivos_rechazados"]) == 1
    assert upload.file.closed


def test_create_validation_job_stores_valid_file(
    monkeypatch,
    tmp_path,
):
    monkeypatch.setattr(
        validation_service,
        "STORAGE_DIR",
        tmp_path,
    )

    content = b"contenido de prueba"
    upload = UploadFile(
        filename="estudiantes.xlsx",
        file=BytesIO(content),
    )

    result = asyncio.run(validation_service.create_validation_job([upload]))

    validation_dir = tmp_path / result["id"]
    stored_file = validation_dir / "originales" / "estudiantes.xlsx"

    assert result["estado"] == "PENDIENTE"
    assert result["total_archivos"] == 1
    assert result["total_archivos_validos"] == 1
    assert result["total_archivos_fallidos"] == 0

    assert stored_file.exists()
    assert stored_file.read_bytes() == content
    assert upload.file.closed

    assert (validation_dir / "metadata.json").exists()
    assert (validation_dir / "errores.json").exists()
    assert (validation_dir / "input.json").exists()


def test_create_validation_job_renames_duplicate_files(
    monkeypatch,
    tmp_path,
):
    monkeypatch.setattr(
        validation_service,
        "STORAGE_DIR",
        tmp_path,
    )

    first_upload = UploadFile(
        filename="datos.xlsx",
        file=BytesIO(b"primer archivo"),
    )

    second_upload = UploadFile(
        filename="datos.xlsx",
        file=BytesIO(b"segundo archivo"),
    )

    result = asyncio.run(
        validation_service.create_validation_job([first_upload, second_upload])
    )

    validation_dir = tmp_path / result["id"]
    originals_dir = validation_dir / "originales"

    assert result["total_archivos_validos"] == 2

    assert (originals_dir / "datos.xlsx").read_bytes() == b"primer archivo"

    assert (originals_dir / "datos_1.xlsx").read_bytes() == b"segundo archivo"

    assert first_upload.file.closed
    assert second_upload.file.closed

def test_create_validation_job_rejects_empty_file(tmp_path, monkeypatch):
    monkeypatch.setattr(
        validation_service,
        "STORAGE_DIR",
        tmp_path,
    )

    upload = UploadFile(
        filename="vacio.xlsx",
        file=BytesIO(b""),
    )

    with pytest.raises(HTTPException) as exc:
        asyncio.run(
            validation_service.create_validation_job([upload])
        )

    assert exc.value.status_code == 400

    detail = exc.value.detail

    assert detail["mensaje"] == "No hay archivos válidos para procesar."
    assert detail["archivos_rechazados"] == [
        {
            "nombre_archivo": "vacio.xlsx",
            "motivo": "El archivo está vacío.",
        }
    ]

    assert upload.file.closed

    # No debe quedar almacenado el archivo vacío.
    stored_files = list(tmp_path.rglob("vacio.xlsx"))
    assert stored_files == []

def test_create_validation_job_rejects_file_when_storage_fails(
    tmp_path,
    monkeypatch,
    caplog,
):
    monkeypatch.setattr(
        validation_service,
        "STORAGE_DIR",
        tmp_path,
    )

    original_open = validation_service.Path.open

    def failing_open(path, *args, **kwargs):
        if path.name == "archivo.xlsx":
            raise OSError("Error simulado de almacenamiento")

        return original_open(path, *args, **kwargs)

    monkeypatch.setattr(
        validation_service.Path,
        "open",
        failing_open,
    )

    upload = UploadFile(
        filename="archivo.xlsx",
        file=BytesIO(b"contenido de prueba"),
    )

    with pytest.raises(HTTPException) as exc:
        asyncio.run(
            validation_service.create_validation_job([upload])
        )

    assert exc.value.status_code == 400

    detail = exc.value.detail

    assert detail["mensaje"] == "No hay archivos válidos para procesar."
    assert detail["archivos_rechazados"] == [
        {
            "nombre_archivo": "archivo.xlsx",
            "motivo": "No fue posible almacenar el archivo.",
        }
    ]

    assert upload.file.closed

    assert list(tmp_path.rglob("archivo.xlsx")) == []

    assert "No fue posible guardar el archivo" in caplog.text