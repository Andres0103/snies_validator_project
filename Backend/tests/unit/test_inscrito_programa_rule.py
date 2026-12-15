
from quality_data.context.data_record import DataRecord
from quality_data.context.load_context import LoadContext
from quality_data.rules.academic.inscrito_programa_tiene_inscrito import (
    InscritoProgramaTieneInscritoRule,
)


def create_record(
    template_name,
    sheet_name,
    values,
    row_number=2,
):
    return DataRecord(
        values=values,
        filename=f"{template_name}.xlsx",
        template_name=template_name,
        sheet_name=sheet_name,
        row_number=row_number,
    )


def create_context():
    return LoadContext(load_id="test-001")


def test_person_exists_in_both_templates():
    context = create_context()

    inscrito = create_record(
        "INSCRITOS_RELACION_INSCRITOS",
        "INSCRITO",
        {
            "ID_TIPO_DOCUMENTO": "CC",
            "NUM_DOCUMENTO": "123456",
            "AÑO": 2026,
            "SEMESTRE": 2,
        },
    )

    programa = create_record(
        "INSCRITO_PROGRAMA",
        "INSCRITO_PROGRAMA",
        {
            "AÑO": 2026,
            "SEMESTRE": 2,
            "ID_TIPO_DOCUMENTO": "CC",
            "NUM_DOCUMENTO": "123456",
            "PRO_CONSECUTIVO": 12345,
        },
    )

    context.add_record(inscrito)
    context.add_record(programa)

    rule = InscritoProgramaTieneInscritoRule()

    issues = rule.validate(context)

    assert issues == []


def test_person_does_not_exist_in_inscritos():
    context = create_context()

    programa = create_record(
        "INSCRITO_PROGRAMA",
        "INSCRITO_PROGRAMA",
        {
            "AÑO": 2026,
            "SEMESTRE": 2,
            "ID_TIPO_DOCUMENTO": "CC",
            "NUM_DOCUMENTO": "123456",
            "PRO_CONSECUTIVO": 12345,
        },
        row_number=5,
    )

    context.add_record(programa)

    rule = InscritoProgramaTieneInscritoRule()

    issues = rule.validate(context)

    assert len(issues) == 1
    assert issues[0].severity == "ERROR"
    assert issues[0].row_number == 5
    assert issues[0].rule_id == "QD_INSCRITO_PROGRAMA_INSCRITO"


def test_person_in_different_period_is_not_a_match():
    context = create_context()

    inscrito = create_record(
        "INSCRITOS_RELACION_INSCRITOS",
        "INSCRITO",
        {
            "ID_TIPO_DOCUMENTO": "CC",
            "NUM_DOCUMENTO": "123456",
            "AÑO": 2026,
            "SEMESTRE": 1,
        },
    )

    programa = create_record(
        "INSCRITO_PROGRAMA",
        "INSCRITO_PROGRAMA",
        {
            "AÑO": 2026,
            "SEMESTRE": 2,
            "ID_TIPO_DOCUMENTO": "CC",
            "NUM_DOCUMENTO": "123456",
            "PRO_CONSECUTIVO": 12345,
        },
    )

    context.add_record(inscrito)
    context.add_record(programa)

    rule = InscritoProgramaTieneInscritoRule()

    issues = rule.validate(context)

    assert len(issues) == 1


def test_document_comparison_ignores_excel_numeric_representation():
    context = create_context()

    inscrito = create_record(
        "INSCRITOS_RELACION_INSCRITOS",
        "INSCRITO",
        {
            "ID_TIPO_DOCUMENTO": "CC",
            "NUM_DOCUMENTO": 123456,
            "AÑO": 2026,
            "SEMESTRE": 2,
        },
    )

    programa = create_record(
        "INSCRITO_PROGRAMA",
        "INSCRITO_PROGRAMA",
        {
            "AÑO": 2026,
            "SEMESTRE": 2,
            "ID_TIPO_DOCUMENTO": "CC",
            "NUM_DOCUMENTO": "123456",
            "PRO_CONSECUTIVO": 12345,
        },
    )

    context.add_record(inscrito)
    context.add_record(programa)

    rule = InscritoProgramaTieneInscritoRule()

    issues = rule.validate(context)

    assert issues == []
