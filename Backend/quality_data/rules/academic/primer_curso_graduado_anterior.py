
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


TEMPLATE_PRIMER_CURSO = "ESTUDIANTES_PRIMER_CURSO"
SHEET_PRIMER_CURSO = "ESTUDIANTE_PRIMER_CURSO"


class PrimerCursoGraduadoAnteriorRule(BaseRule):

    rule_id = "RPC_001"

    rule_name = (
        "Estudiante de primer curso ya se encuentra "
        "graduado en un semestre anterior"
    )

    description = (
        "Verifica que una persona registrada en ESTUDIANTE_PRIMER_CURSO "
        "no tenga un registro de graduación en un semestre anterior "
        "para el mismo programa."
    )

    def __init__(self, academic_repository: AcademicRepository):
        self.academic_repository = academic_repository

    def validate(self, context: LoadContext) -> list[QualityIssue]:

        issues: list[QualityIssue] = []

        primer_curso_sheets = context.records_by_template.get(
            TEMPLATE_PRIMER_CURSO,
            {},
        )

        records = primer_curso_sheets.get(
            SHEET_PRIMER_CURSO,
            [],
        )

        for record in records:

            document_type = normalize_text(
                get_value(record, "ID_TIPO_DOCUMENTO")
            )

            document = normalize_document(
                get_value(record, "NUM_DOCUMENTO")
            )

            program_code = normalize_numeric_code(
                get_value(record, "PRO_CONSECUTIVO")
            )

            period = build_oracle_period(
                get_value(record, "AÑO"),
                get_value(record, "SEMESTRE"),
            )

            if not all([
                document_type,
                document,
                program_code,
                period,
            ]):
                continue

            # La regla aplica desde el periodo 1998-1.
            if int(period.replace("-", "")) < 19981:
                continue

            has_graduated_before = (
                self.academic_repository.has_graduated_before(
                    document=document,
                    document_type=document_type,
                    snies_program_code=program_code,
                    period=period,
                )
            )

            if not has_graduated_before:
                continue

            issues.append(
                QualityIssue(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    severity="ERROR",
                    message=(
                        "El estudiante registrado en PRIMER CURSO "
                        "ya se encuentra graduado en un semestre "
                        "anterior para el mismo programa."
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
                        "PRO_CONSECUTIVO": program_code,
                        "PERIODO_PRIMER_CURSO": period,
                    },
                )
            )

        return issues
