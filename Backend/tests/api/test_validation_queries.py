import api.services.validation_service as validation_service

from uuid import uuid4



def test_get_artifact_path_returns_existing_marked_file(
    monkeypatch,
    tmp_path,
):
    """Comprueba que se obtiene la ruta de un Excel marcado existente."""

    marked_dir = tmp_path / "marcados"
    marked_dir.mkdir()

    filename = "estudiantes_marcado.xlsx"
    marked_path = marked_dir / filename
    marked_path.write_bytes(b"excel marcado de prueba")

    monkeypatch.setattr(
        validation_service,
        "get_validation_directory",
        lambda validation_id: tmp_path,
    )

    result = validation_service.get_artifact_path(
        "test-validation",
        filename,
    )

    assert result == marked_path
    assert result.is_file()


def test_get_artifact_path_returns_none_when_directory_not_found(
    monkeypatch,
):
    """Comprueba que no se obtiene un artefacto sin directorio."""

    monkeypatch.setattr(
        validation_service,
        "get_validation_directory",
        lambda validation_id: None,
    )

    result = validation_service.get_artifact_path(
        "validation-inexistente",
        "reporte",
    )

    assert result is None


def test_get_artifact_path_rejects_path_traversal(
    monkeypatch,
    tmp_path,
):
    """Comprueba que se rechazan rutas fuera del directorio permitido."""

    monkeypatch.setattr(
        validation_service,
        "get_validation_directory",
        lambda validation_id: tmp_path,
    )

    result = validation_service.get_artifact_path(
        "test-validation",
        "../archivo_marcado.xlsx",
    )

    assert result is None


def test_get_artifact_path_rejects_invalid_marked_filename(
    monkeypatch,
    tmp_path,
):
    """Comprueba que se rechazan archivos que no cumplen el sufijo."""

    monkeypatch.setattr(
        validation_service,
        "get_validation_directory",
        lambda validation_id: tmp_path,
    )

    result = validation_service.get_artifact_path(
        "test-validation",
        "estudiantes.xlsx",
    )

    assert result is None


def test_get_artifact_path_returns_none_when_marked_file_not_found(
    monkeypatch,
    tmp_path,
):
    """Comprueba que no se devuelve la ruta de un archivo inexistente."""

    marked_dir = tmp_path / "marcados"
    marked_dir.mkdir()

    monkeypatch.setattr(
        validation_service,
        "get_validation_directory",
        lambda validation_id: tmp_path,
    )

    result = validation_service.get_artifact_path(
        "test-validation",
        "estudiantes_marcado.xlsx",
    )

    assert result is None


def test_get_validation_returns_metadata(tmp_path, monkeypatch):
    validation_id = str(uuid4())
    validation_dir = tmp_path / validation_id
    validation_dir.mkdir()

    metadata = {
        "id": validation_id,
        "estado": "COMPLETADO",
        "progreso": 100,
    }

    validation_service.write_json(
        validation_dir / "metadata.json",
        metadata,
    )

    monkeypatch.setattr(
        validation_service,
        "STORAGE_DIR",
        tmp_path,
    )

    result = validation_service.get_validation(validation_id)

    assert result == metadata


def test_get_validation_returns_none_when_directory_does_not_exist(
    tmp_path,
    monkeypatch,
):
    monkeypatch.setattr(
        validation_service,
        "STORAGE_DIR",
        tmp_path,
    )

    result = validation_service.get_validation(str(uuid4()))

    assert result is None


def test_get_validation_returns_none_when_id_is_invalid(
    tmp_path,
    monkeypatch,
):
    monkeypatch.setattr(
        validation_service,
        "STORAGE_DIR",
        tmp_path,
    )

    result = validation_service.get_validation("../invalid-id")

    assert result is None


def test_get_validation_returns_none_when_metadata_is_missing(
    tmp_path,
    monkeypatch,
):
    validation_id = str(uuid4())
    validation_dir = tmp_path / validation_id
    validation_dir.mkdir()

    monkeypatch.setattr(
        validation_service,
        "STORAGE_DIR",
        tmp_path,
    )

    result = validation_service.get_validation(validation_id)

    assert result is None


def test_list_validations_returns_empty_when_storage_does_not_exist(
    tmp_path,
    monkeypatch,
):
    storage_dir = tmp_path / "storage"

    monkeypatch.setattr(
        validation_service,
        "STORAGE_DIR",
        storage_dir,
    )

    result = validation_service.list_validations()

    assert result == []


def test_list_validations_returns_validations_ordered_by_creation_date(
    tmp_path,
    monkeypatch,
):
    storage_dir = tmp_path / "storage"
    storage_dir.mkdir()

    validations = [
        {
            "id": str(uuid4()),
            "creado_en": "2026-01-10T10:00:00",
        },
        {
            "id": str(uuid4()),
            "creado_en": "2026-01-12T10:00:00",
        },
        {
            "id": str(uuid4()),
            "creado_en": "2026-01-11T10:00:00",
        },
    ]

    for validation in validations:
        validation_dir = storage_dir / validation["id"]
        validation_dir.mkdir()

        validation_service.write_json(
            validation_dir / "metadata.json",
            validation,
        )

    monkeypatch.setattr(
        validation_service,
        "STORAGE_DIR",
        storage_dir,
    )

    result = validation_service.list_validations()

    assert len(result) == 3
    assert [item["creado_en"] for item in result] == [
        "2026-01-12T10:00:00",
        "2026-01-11T10:00:00",
        "2026-01-10T10:00:00",
    ]


def test_list_validations_ignores_invalid_directories_and_files(
    tmp_path,
    monkeypatch,
):
    storage_dir = tmp_path / "storage"
    storage_dir.mkdir()

    invalid_dir = storage_dir / "directorio_invalido"
    invalid_dir.mkdir()

    regular_file = storage_dir / "archivo.txt"
    regular_file.write_text("No es un directorio", encoding="utf-8")

    monkeypatch.setattr(
        validation_service,
        "STORAGE_DIR",
        storage_dir,
    )

    result = validation_service.list_validations()

    assert result == []


def test_list_validations_ignores_directories_without_metadata(
    tmp_path,
    monkeypatch,
):
    storage_dir = tmp_path / "storage"
    storage_dir.mkdir()

    validation_dir = storage_dir / str(uuid4())
    validation_dir.mkdir()

    monkeypatch.setattr(
        validation_service,
        "STORAGE_DIR",
        storage_dir,
    )

    result = validation_service.list_validations()

    assert result == []


def test_get_validation_errors_returns_errors_data(
    tmp_path,
    monkeypatch,
):
    validation_id = str(uuid4())
    validation_dir = tmp_path / validation_id
    validation_dir.mkdir()

    errors_data = {
        "items": [
            {
                "nombre_archivo": "estudiantes.xlsx",
                "hoja": "Datos",
                "fila": 5,
                "columna": "A",
                "valor": "123",
                "mensaje": "Código inválido",
                "severidad": "ERROR",
            }
        ]
    }

    validation_service.write_json(
        validation_dir / "errores.json",
        errors_data,
    )

    monkeypatch.setattr(
        validation_service,
        "STORAGE_DIR",
        tmp_path,
    )

    result = validation_service.get_validation_errors(validation_id)

    assert result == errors_data


def test_get_validation_errors_returns_none_when_directory_does_not_exist(
    tmp_path,
    monkeypatch,
):
    monkeypatch.setattr(
        validation_service,
        "STORAGE_DIR",
        tmp_path,
    )

    result = validation_service.get_validation_errors(str(uuid4()))

    assert result is None


def test_get_validation_errors_returns_none_when_id_is_invalid(
    tmp_path,
    monkeypatch,
):
    monkeypatch.setattr(
        validation_service,
        "STORAGE_DIR",
        tmp_path,
    )

    result = validation_service.get_validation_errors("../invalid-id")

    assert result is None


def test_get_validation_errors_returns_none_when_file_is_missing(
    tmp_path,
    monkeypatch,
):
    validation_id = str(uuid4())
    validation_dir = tmp_path / validation_id
    validation_dir.mkdir()

    monkeypatch.setattr(
        validation_service,
        "STORAGE_DIR",
        tmp_path,
    )

    result = validation_service.get_validation_errors(validation_id)

    assert result is None

def test_get_artifact_path_returns_existing_report(
    monkeypatch,
    tmp_path,
):
    """Comprueba que se obtiene la ruta de un reporte existente."""

    report_path = tmp_path / "reporte_validacion.xlsx"
    report_path.write_bytes(b"reporte de prueba")

    monkeypatch.setattr(
        validation_service,
        "get_validation_directory",
        lambda validation_id: tmp_path,
    )

    result = validation_service.get_artifact_path(
        "test-validation",
        "reporte",
    )

    assert result == report_path
    assert result.is_file()
