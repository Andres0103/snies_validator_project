from quality_data.context.data_record import DataRecord
from quality_data.context.load_context import LoadContext
from quality_data.repositories.academic_repository import AcademicRepository
from quality_data.rules.base_rule import BaseRule
from quality_data.schemas.quality_issue import QualityIssue

from quality_data.rules.academic.academic_record_utils import (
    normalize_text,
    normalize_document,
    normalize_numeric_code,
    build_oracle_period,
    get_value,
)

TEMPLATE_ADMITIDOS = "ADMITIDOS"


class AdmitidoGraduadoAnteriorRule(BaseRule):
    rule_id = "RA_001"

    rule_name = "Admitido ya se encuentra graduado en un semestre anterior"

    description = (
        "Verifica que una persona registrada en ADMITIDOS "
        "no tenga un registro de graduación en un semestre anterior."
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

            snies_program_code = normalize_numeric_code(
                get_value(record, "PRO_CONSECUTIVO")
            )

            period = build_oracle_period(
                get_value(record, "AÑO"),
                get_value(record, "SEMESTRE"),
            )

            # Se necesitan todos los datos para comprobar
            # la graduación en el mismo programa.
            if not all(
                [
                    document_type,
                    document,
                    snies_program_code,
                    period,
                ]
            ):
                continue

            has_graduated_before = self.academic_repository.has_graduated_before(
                document=document,
                document_type=document_type,
                snies_program_code=snies_program_code,
                period=period,
            )

            if not has_graduated_before:
                continue

            issues.append(
                QualityIssue(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    severity="ERROR",
                    message=(
                        "La persona registrada en ADMITIDOS ya se "
                        "encuentra graduada en un semestre anterior "
                        "del mismo programa."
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
                        "PRO_CONSECUTIVO",
                    ],
                    values={
                        "AÑO": get_value(record, "AÑO"),
                        "SEMESTRE": get_value(record, "SEMESTRE"),
                        "ID_TIPO_DOCUMENTO": document_type,
                        "NUM_DOCUMENTO": document,
                        "PRO_CONSECUTIVO": snies_program_code,
                        "PERIODO_ADMISION": period,
                    },
                )
            )

        return issues
