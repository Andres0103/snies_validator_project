
from unittest.mock import Mock

from quality_data.context.data_record import DataRecord
from quality_data.context.load_context import LoadContext
from quality_data.repositories.academic_repository import AcademicRepository
from quality_data.rules import get_all_quality_rules
from quality_data.services.quality_validation_service import (
    QualityValidationService,
)


def test_quality_service_executes_registered_rules():

    repository = Mock(spec=AcademicRepository)

    repository.has_matriculation_before.return_value = True

    context = LoadContext(load_id="integration-test")

    # Registro en INSCRITOS - Relación de Inscritos.
    context.add_record(
        DataRecord(
            values={
                "AÑO": "2025",
                "SEMESTRE": "1",
                "ID_TIPO_DOCUMENTO": "CC",
                "NUM_DOCUMENTO": "1005178245",
            },
            filename="inscritos.xlsx",
            template_name="INSCRITOS_RELACION_INSCRITOS",
            sheet_name="INSCRITO",
            row_number=2,
        )
    )

    # Registro en INSCRITO_PROGRAMA.
    context.add_record(
        DataRecord(
            values={
                "AÑO": "2025",
                "SEMESTRE": "1",
                "ID_TIPO_DOCUMENTO": "CC",
                "NUM_DOCUMENTO": "1005178245",
                "PRO_CONSECUTIVO": "10578",
            },
            filename="inscrito_programa.xlsx",
            template_name="INSCRITO_PROGRAMA",
            sheet_name="INSCRITO_PROGRAMA",
            row_number=2,
        )
    )

    rules = get_all_quality_rules(repository)

    service = QualityValidationService(rules)

    issues = service.validate(context)

    # La relación entre plantillas existe.
    assert not any(
        issue.rule_id == "QD_INSCRITO_PROGRAMA_INSCRITO"
        for issue in issues
    )

    # La matrícula anterior genera el hallazgo RI_017.
    assert any(
        issue.rule_id == "RI_017"
        for issue in issues
    )

    repository.has_matriculation_before.assert_called_once()
