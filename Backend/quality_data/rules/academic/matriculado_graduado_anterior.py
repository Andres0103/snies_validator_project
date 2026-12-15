from typing import Any

from quality_data.context.load_context import LoadContext
from quality_data.repositories.academic_repository import AcademicRepository
from quality_data.rules.base_rule import BaseRule
from quality_data.schemas.quality_issue import QualityIssue

from quality_data.rules.academic.academic_record_utils import (
    normalize_text,
    normalize_document,
    normalize_numeric_code,
    get_value,
)

def build_oracle_period(year: Any, semester: Any) -> str | None:
    """
    Construye el periodo en formato YYYY-S,
    siguiendo el formato utilizado por las demás
    reglas académicas.
    """
    try:
        normalized_year = str(int(float(str(year).strip())))
        normalized_semester = str(int(float(str(semester).strip())))
    except (ValueError, TypeError, AttributeError):
        return None

    if len(normalized_year) != 4:
        return None

    if normalized_semester not in {"1", "2"}:
        return None

    return f"{normalized_year}-{normalized_semester}"


class MatriculadoGraduadoAnteriorRule(BaseRule):

    rule_id = "RM_003"

    rule_name = "Matriculado ya se encuentra graduado " "en un semestre anterior"

    description = (
        "Verifica que una persona registrada como MATRICULADO "
        "no se encuentre graduada en un semestre anterior "
        "para el mismo programa."
    )

    def __init__(self, academic_repository: AcademicRepository):
        self.academic_repository = academic_repository

    def validate(self, context: LoadContext) -> list[QualityIssue]:

        issues: list[QualityIssue] = []

        for template_name, sheets in context.records_by_template.items():

            normalized_template = normalize_text(template_name)

            if "MATRICULADO" not in normalized_template:
                continue

            if "RETIRO" in normalized_template:
                continue

            for sheet_name, records in sheets.items():

                normalized_sheet = normalize_text(sheet_name)

                if "MATRICULADO" not in normalized_sheet:
                    continue

                for record in records:

                    document_type = normalize_text(
                        get_value(record, "ID_TIPO_DOCUMENTO")
                    )

                    document = normalize_document(get_value(record, "NUM_DOCUMENTO"))

                    snies_program_code = normalize_numeric_code(
                        get_value(record, "PRO_CONSECUTIVO")
                    )

                    period = build_oracle_period(
                        get_value(record, "AÑO"),
                        get_value(record, "SEMESTRE"),
                    )

                    # Los datos faltantes o inválidos corresponden
                    # a validaciones estructurales diferentes.
                    if not all(
                        [
                            document_type,
                            document,
                            snies_program_code,
                            period,
                        ]
                    ):
                        continue

                    has_graduated_before = (
                        self.academic_repository.has_graduated_before(
                            document=document,
                            document_type=document_type,
                            snies_program_code=snies_program_code,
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
                                "La persona registrada como MATRICULADO "
                                "ya se encuentra graduada en un semestre "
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
                                "PRO_CONSECUTIVO": snies_program_code,
                                "PERIODO_MATRICULA": period,
                            },
                        )
                    )

        return issues
