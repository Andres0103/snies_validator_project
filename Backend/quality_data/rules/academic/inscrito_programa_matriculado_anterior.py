
from typing import Any

from quality_data.context.load_context import LoadContext
from quality_data.repositories.academic_repository import AcademicRepository
from quality_data.schemas.quality_issue import QualityIssue
from quality_data.rules.base_rule import BaseRule


TEMPLATE_NAME = "INSCRITO_PROGRAMA"
SHEET_NAME = "INSCRITO_PROGRAMA"


def _get_value(values: dict[str, Any], field: str) -> Any:
    return values.get(field)


def _normalize_text(value: Any) -> str:
    if value is None:
        return ""

    return str(value).strip().upper()


def _normalize_period(year: Any, semester: Any) -> str | None:
    """
    Construye un periodo SNIES con formato AAAAS.

    Ejemplo:
        año = 2025
        semestre = 1
        resultado = "20251"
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

    return f"{normalized_year}{normalized_semester}"


class InscritoProgramaMatriculadoAnteriorRule(BaseRule):

    rule_id = "RI_017"

    rule_name = (
        "Inscrito programa ya se encuentra matriculado "
        "en un semestre anterior"
    )

    description = (
        "Identifica registros de inscritos posteriores al registro "
        "de una matrícula anterior de la misma persona."
    )

    def __init__(self, academic_repository: AcademicRepository):
        self.academic_repository = academic_repository

    def validate(self, context: LoadContext) -> list[QualityIssue]:

        issues: list[QualityIssue] = []

        sheets = context.records_by_template.get(
            TEMPLATE_NAME,
            {}
        )

        records = sheets.get(SHEET_NAME, [])

        for record in records:

            values = record.values

            document_type = _normalize_text(
                _get_value(values, "ID_TIPO_DOCUMENTO")
            )

            document = _normalize_text(
                _get_value(values, "NUM_DOCUMENTO")
            )

            snies_program_code = _normalize_text(
                _get_value(values, "PRO_CONSECUTIVO")
            )

            period = _normalize_period(
                _get_value(values, "AÑO"),
                _get_value(values, "SEMESTRE"),
            )

            # Los campos faltantes o inválidos corresponden
            # a validaciones estructurales diferentes.
            if not all([
                document_type,
                document,
                period,
            ]):
                continue

            has_previous_matriculation = (
                self.academic_repository.has_matriculation_before(
                    document=document,
                    document_type=document_type,
                    period=period,
                )
            )

            if not has_previous_matriculation:
                continue

            issues.append(
                QualityIssue(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    severity="ERROR",
                    message=(
                        "La persona registrada en INSCRITO_PROGRAMA "
                        "presenta una inscripción posterior al registro "
                        "de una matrícula en un semestre anterior."
                    ),
                    filename=record.filename,
                    template_name=record.template_name,
                    sheet_name=record.sheet_name,
                    row_number=record.row_number,
                    fields=[
                        "ID_TIPO_DOCUMENTO",
                        "NUM_DOCUMENTO",
                        "PRO_CONSECUTIVO",
                        "AÑO",
                        "SEMESTRE",
                    ],
                    values={
                        "ID_TIPO_DOCUMENTO": document_type,
                        "NUM_DOCUMENTO": document,
                        "PRO_CONSECUTIVO": snies_program_code,
                        "PERIODO_INSCRIPCION": period,
                    },
                )
            )

        return issues
