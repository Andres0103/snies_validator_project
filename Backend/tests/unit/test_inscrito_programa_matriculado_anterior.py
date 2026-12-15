
from unittest.mock import Mock

from quality_data.context.data_record import DataRecord
from quality_data.context.load_context import LoadContext

from quality_data.rules.academic.inscrito_programa_matriculado_anterior import (
    InscritoProgramaMatriculadoAnteriorRule,
)


def build_record(
    year="2025",
    semester="1",
    document="1005178245",
    document_type="CC",
    program_code="10578",
):
    return DataRecord(
        values={
            "AÑO": year,
            "SEMESTRE": semester,
            "ID_TIPO_DOCUMENTO": document_type,
            "NUM_DOCUMENTO": document,
            "PRO_CONSECUTIVO": program_code,
        },
        filename="inscrito_programa.xlsx",
        template_name="INSCRITO_PROGRAMA",
        sheet_name="INSCRITO_PROGRAMA",
        row_number=2,
    )


def build_context(record):
    context = LoadContext(load_id="test-load")
    context.add_record(record)
    return context


def test_generates_issue_when_previous_matriculation_exists():
    repository = Mock()
    repository.has_matriculation_before.return_value = True

    rule = InscritoProgramaMatriculadoAnteriorRule(repository)

    issues = rule.validate(build_context(build_record()))

    assert len(issues) == 1
    assert issues[0].rule_id == "RI_017"
    assert issues[0].severity == "ERROR"
    assert issues[0].row_number == 2

    repository.has_matriculation_before.assert_called_once_with(
        document="1005178245",
        document_type="CC",
        snies_program_code="10578",
        period="20251",
    )


def test_does_not_generate_issue_without_previous_matriculation():
    repository = Mock()
    repository.has_matriculation_before.return_value = False

    rule = InscritoProgramaMatriculadoAnteriorRule(repository)

    issues = rule.validate(build_context(build_record()))

    assert issues == []


def test_skips_record_with_missing_required_fields():
    repository = Mock()

    rule = InscritoProgramaMatriculadoAnteriorRule(repository)

    record = build_record(document="")
    issues = rule.validate(build_context(record))

    assert issues == []
    repository.has_matriculation_before.assert_not_called()


def test_skips_record_with_invalid_period():
    repository = Mock()

    rule = InscritoProgramaMatriculadoAnteriorRule(repository)

    record = build_record(semester="3")
    issues = rule.validate(build_context(record))

    assert issues == []
    repository.has_matriculation_before.assert_not_called()
