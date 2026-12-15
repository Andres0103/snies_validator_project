from quality_data.context.load_context import LoadContext
from quality_data.repositories.academic_repository import AcademicRepository
from quality_data.rules.base_rule import BaseRule
from quality_data.schemas.quality_issue import QualityIssue

from quality_data.rules.academic.academic_record_utils import (
    normalize_text,
    normalize_document,
    build_oracle_period,
    get_value,
)

TEMPLATE_ADMITIDOS = "ADMITIDOS"


class AdmitidoNoReportadoComoInscritoRule(BaseRule):
    rule_id = "RA_009"
    rule_name = "Admitido no se encuentra reportado como inscrito"
    description = (
        "Verifica que cada persona registrada en ADMITIDO tenga un registro "
        "como inscrita en el mismo periodo o en un periodo anterior, "
        "comparando tipo y número de documento."
    )

    def __init__(self, academic_repository: AcademicRepository):
        self.academic_repository = academic_repository

    def validate(self, context: LoadContext) -> list[QualityIssue]:
        issues: list[QualityIssue] = []
        admitidos_sheets = context.records_by_template.get(TEMPLATE_ADMITIDOS, {})
        admitido_records = admitidos_sheets.get("ADMITIDO", [])

        for record in admitido_records:
            document_type = normalize_text(get_value(record, "ID_TIPO_DOCUMENTO"))
            document = normalize_document(get_value(record, "NUM_DOCUMENTO"))
            period = build_oracle_period(
                get_value(record, "AÑO"),
                get_value(record, "SEMESTRE"),
            )

            if not all([document_type, document, period]):
                continue

            exists_as_inscrito = (
                self.academic_repository.has_inscrito_on_or_before_admission(
                    document=document,
                    document_type=document_type,
                    period=period,
                )
            )

            if exists_as_inscrito:
                continue

            issues.append(
                QualityIssue(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    severity="ERROR",
                    message=(
                        "La persona registrada en ADMITIDO no aparece como "
                        "inscrita en el mismo periodo ni en un periodo anterior."
                    ),
                    filename=record.filename,
                    template_name=record.template_name,
                    sheet_name=record.sheet_name,
                    row_number=record.row_number,
                    fields=[
                        "AÑO",
                        "SEMESTRE",
                        "ID_TIPO_DOCUMENTO",
                        "NUM_DOCUMENTO",
                    ],
                    values={
                        "AÑO": get_value(record, "AÑO"),
                        "SEMESTRE": get_value(record, "SEMESTRE"),
                        "ID_TIPO_DOCUMENTO": document_type,
                        "NUM_DOCUMENTO": document,
                        "PERIODO_ADMISION": period,
                    },
                )
            )

        return issues
