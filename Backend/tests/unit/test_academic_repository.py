from unittest.mock import MagicMock

from quality_data.repositories.academic_repository import AcademicRepository


def create_repository(fetchone_result):
    cursor = MagicMock()
    cursor.fetchone.return_value = fetchone_result

    connection = MagicMock()
    connection.cursor.return_value.__enter__.return_value = cursor

    connection_factory = MagicMock(return_value=connection)

    repository = AcademicRepository(connection_factory=connection_factory)

    return repository, cursor, connection


def test_returns_true_when_previous_enrollment_exists():
    repository, cursor, connection = create_repository((1,))

    result = repository.has_matriculation_before(
        document="123456",
        document_type="CC",
        snies_program_code="10001",
        period="20271",
    )

    assert result is True
    connection.close.assert_called_once()


def test_returns_false_when_previous_enrollment_does_not_exist():
    repository, cursor, connection = create_repository(None)

    result = repository.has_matriculation_before(
        document="123456",
        document_type="CC",
        snies_program_code="10001",
        period="20271",
    )

    assert result is False
    connection.close.assert_called_once()


def test_query_uses_all_four_identification_parameters():
    repository, cursor, connection = create_repository(None)

    repository.has_matriculation_before(
        document="123456",
        document_type="CC",
        snies_program_code="10001",
        period="20271",
    )

    parameters = cursor.execute.call_args.args[1]


    assert parameters == {
        "document": "123456",
        "document_type": "CC",
        "snies_program_code": "10001",
        "period": "20271",
    }


def test_connection_is_closed_when_query_fails():
    repository, cursor, connection = create_repository(None)

    cursor.execute.side_effect = RuntimeError("Oracle error")

    try:
        repository.has_matriculation_before(
            document="123456",
            document_type="CC",
            snies_program_code="10001",
            period="20271",
        )
        assert False, "Se esperaba una excepción"

    except RuntimeError:
        connection.close.assert_called_once()
