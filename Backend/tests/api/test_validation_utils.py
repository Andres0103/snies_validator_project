from datetime import datetime, timezone
from uuid import uuid4

import api.services.validation_service as validation_service

def test_current_datetime_returns_utc_iso_format():
    result = validation_service.current_datetime()

    parsed = datetime.fromisoformat(result)

    assert parsed.tzinfo is not None
    assert parsed.utcoffset() == timezone.utc.utcoffset(parsed)


def test_normalize_validation_id_returns_canonical_uuid():
    validation_id = str(uuid4()).upper()

    result = validation_service.normalize_validation_id(validation_id)

    assert result == validation_id.lower()


def test_normalize_validation_id_rejects_invalid_values():
    assert validation_service.normalize_validation_id("invalid") is None
    assert validation_service.normalize_validation_id(None) is None
    assert validation_service.normalize_validation_id("") is None


def test_get_validation_directory_returns_existing_directory(
    monkeypatch,
    tmp_path,
):
    validation_id = str(uuid4())
    validation_dir = tmp_path / validation_id
    validation_dir.mkdir()

    monkeypatch.setattr(
        validation_service,
        "STORAGE_DIR",
        tmp_path,
    )

    result = validation_service.get_validation_directory(validation_id)

    assert result == validation_dir


def test_get_validation_directory_returns_none_when_missing(
    monkeypatch,
    tmp_path,
):
    monkeypatch.setattr(
        validation_service,
        "STORAGE_DIR",
        tmp_path,
    )

    result = validation_service.get_validation_directory(str(uuid4()))

    assert result is None


def test_get_validation_directory_rejects_invalid_id(
    monkeypatch,
    tmp_path,
):
    monkeypatch.setattr(
        validation_service,
        "STORAGE_DIR",
        tmp_path,
    )

    result = validation_service.get_validation_directory("../invalid")

    assert result is None


def test_write_json_creates_parent_and_writes_data(tmp_path):
    destination = tmp_path / "nested" / "metadata.json"
    data = {"estado": "COMPLETADO", "total": 3}

    validation_service.write_json(destination, data)

    assert destination.exists()
    assert validation_service.read_json(destination) == data
    assert not destination.with_suffix(".tmp").exists()


def test_write_json_replaces_existing_file(tmp_path):
    destination = tmp_path / "metadata.json"

    destination.write_text(
        '{"estado": "PENDIENTE"}',
        encoding="utf-8",
    )

    new_data = {"estado": "COMPLETADO"}

    validation_service.write_json(destination, new_data)

    assert validation_service.read_json(destination) == new_data


def test_read_json_returns_none_when_file_does_not_exist(
    tmp_path,
):
    result = validation_service.read_json(tmp_path / "inexistente.json")

    assert result is None


def test_safe_filename_removes_directory_components():
    result = validation_service.safe_filename("../../datos.xlsx")

    assert result == "datos.xlsx"


def test_safe_filename_replaces_invalid_characters():
    result = validation_service.safe_filename("estudiantes 2026.xlsx")

    assert result == "estudiantes_2026.xlsx"


def test_safe_filename_uses_default_when_filename_is_none():
    result = validation_service.safe_filename(None)

    assert result == "archivo.xlsx"


def test_safe_filename_uses_default_when_filename_is_empty():
    result = validation_service.safe_filename("")

    assert result == "archivo.xlsx"
