from typing import Any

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


def normalize_program_code(value: Any) -> str:
    if value is None:
        return ""

    if isinstance(value, float) and value.is_integer():
        return str(int(value))

    text = normalize_text(value)
    if text.endswith(".0") and text[:-2].isdigit():
        return text[:-2]
    return text


class AdmitidoPrimerCursoAnteriorRule(BaseRule):
    rule_id = "RA_005"
    rule_name = (
        "Admitido ya se encuentra reportado como estudiante "
        "de primer curso en un semestre anterior"
    )
    description = (
        "Verifica si la persona admitida tiene una matrícula anterior "
        "en el mismo programa, usada como evidencia operativa de un "
        "reporte previo de primer curso."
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
            program_code = normalize_program_code(
                get_value(record, "COD_PROGRAMA", "COD_SNIES", "PRO_CONSECUTIVO")
            )
            period = build_oracle_period(
                get_value(record, "AÑO"),
                get_value(record, "SEMESTRE"),
            )

            # Sin identificador, programa o periodo no es posible hacer el cruce.
            if not all([document_type, document, program_code, period]):
                continue

            found_previous_record = (
                self.academic_repository.has_first_course_before_admission(
                    document=document,
                    document_type=document_type,
                    program_code=program_code,
                    period=period,
                )
            )
            if not found_previous_record:
                continue

            issues.append(
                QualityIssue(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    severity="ERROR",
                    message=(
                        "La persona registrada en ADMITIDOS ya presenta una "
                        "matrícula en un semestre anterior para el mismo programa; "
                        "se toma como evidencia operativa de un primer curso previo."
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
                        "COD_PROGRAMA",
                    ],
                    values={
                        "AÑO": get_value(record, "AÑO"),
                        "SEMESTRE": get_value(record, "SEMESTRE"),
                        "ID_TIPO_DOCUMENTO": document_type,
                        "NUM_DOCUMENTO": document,
                        "COD_PROGRAMA": program_code,
                        "PERIODO_ADMISION": period,
                    },
                )
            )

        return issues
