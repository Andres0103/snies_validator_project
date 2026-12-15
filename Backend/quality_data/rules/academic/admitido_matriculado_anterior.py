from quality_data.context.load_context import LoadContext
from quality_data.repositories.academic_repository import AcademicRepository
from quality_data.rules.base_rule import BaseRule
from quality_data.schemas.quality_issue import QualityIssue

TEMPLATE_ADMITIDOS = "ADMITIDOS"

from quality_data.rules.academic.academic_record_utils import (
    normalize_text,
    normalize_document,
    build_oracle_period,
    get_value,
)


class AdmitidoMatriculadoAnteriorRule(BaseRule):
    rule_id = "RA_003"

    rule_name = "Admitido ya se encuentra matriculado " "en un semestre anterior"

    description = (
        "Verifica que una persona registrada en ADMITIDOS "
        "no tenga una matrícula en un semestre anterior "
        "al periodo de admisión."
    )

    def __init__(self, academic_repository: AcademicRepository):
        self.academic_repository = academic_repository

    def validate(self, context: LoadContext) -> list[QualityIssue]:
        issues: list[QualityIssue] = []

        admitidos_sheets = context.records_by_template.get(
            TEMPLATE_ADMITIDOS,
            {},
        )

        admitido_records = admitidos_sheets.get(
            "ADMITIDO",
            [],
        )

        if not admitido_records:
            return issues

        for record in admitido_records:
            document_type = normalize_text(get_value(record, "ID_TIPO_DOCUMENTO"))

            document = normalize_document(get_value(record, "NUM_DOCUMENTO"))

            period = build_oracle_period(
                get_value(record, "AÑO"),
                get_value(record, "SEMESTRE"),
            )

            if not all([document_type, document, period]):
                continue

            has_matriculation_before = (
                self.academic_repository.has_matriculation_before(
                    document=document,
                    document_type=document_type,
                    period=period,
                )
            )

            if not has_matriculation_before:
                continue

            issues.append(
                QualityIssue(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    severity="ERROR",
                    message=(
                        "La persona registrada en ADMITIDOS "
                        "ya se encuentra matriculada en un "
                        "semestre anterior al periodo de admisión."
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
