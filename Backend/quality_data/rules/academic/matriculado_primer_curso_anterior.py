
import unicodedata
from typing import Any

from quality_data.context.data_record import DataRecord
from quality_data.context.load_context import LoadContext
from quality_data.repositories.academic_repository import AcademicRepository
from quality_data.rules.base_rule import BaseRule
from quality_data.schemas.quality_issue import QualityIssue


def normalize_text(value: Any) -> str:
    if value is None:
        return ""

    text = str(value).strip().upper()
    text = unicodedata.normalize("NFKD", text)

    return "".join(
        character
        for character in text
        if not unicodedata.combining(character)
    )


def normalize_document(value: Any) -> str:
    if value is None:
        return ""

    if isinstance(value, float) and value.is_integer():
        return str(int(value))

    text = str(value).strip()

    if text.endswith(".0") and text[:-2].isdigit():
        return text[:-2]

    return text.upper()


def normalize_numeric_code(value: Any) -> str:
    if value is None:
        return ""

    if isinstance(value, float) and value.is_integer():
        return str(int(value))

    text = str(value).strip()

    if text.endswith(".0") and text[:-2].isdigit():
        return text[:-2]

    return text


def get_value(record: DataRecord, field: str) -> Any:
    normalized_field = normalize_text(field)

    for key, value in record.values.items():
        if normalize_text(key) == normalized_field:
            return value

    return None


def build_period(year: Any, semester: Any) -> int | None:
    try:
        normalized_year = int(float(str(year).strip()))
        normalized_semester = int(float(str(semester).strip()))
    except (ValueError, TypeError, AttributeError):
        return None

    if normalized_year < 1900 or normalized_semester not in (1, 2):
        return None

    return normalized_year * 10 + normalized_semester


class MatriculadoPrimerCursoAnteriorRule(BaseRule):

    rule_id = "RS_005"

    rule_name = "Estudiante de primer curso antes de matriculado"

    description = (
        "Identifica estudiantes cuyo periodo de primer curso "
        "es anterior al periodo de matrícula en el mismo programa."
    )

    def __init__(self, academic_repository: AcademicRepository):
        self.academic_repository = academic_repository

    def validate(self, context: LoadContext) -> list[QualityIssue]:

        issues: list[QualityIssue] = []

        matriculado_sheets = context.records_by_template.get(
            "MATRICULADO",
            {},
        )

        matriculado_records = matriculado_sheets.get(
            "MATRICULADO",
            [],
        )

        for record in matriculado_records:

            document_type = normalize_text(
                get_value(record, "ID_TIPO_DOCUMENTO")
            )

            document = normalize_document(
                get_value(record, "NUM_DOCUMENTO")
            )

            program_code = normalize_numeric_code(
                get_value(record, "PRO_CONSECUTIVO")
            )

            matriculation_period = build_period(
                get_value(record, "AÑO"),
                get_value(record, "SEMESTRE"),
            )

            first_course_period = build_period(
                get_value(record, "AÑO_PRIMER_CURSO"),
                get_value(record, "SEMESTRE_PRIMER_CURSO"),
            )

            # Los datos faltantes o inválidos corresponden
            # a validaciones estructurales diferentes.
            if not all([
                document_type,
                document,
                program_code,
                matriculation_period,
                first_course_period,
            ]):
                continue

            # La regla aplica desde el periodo 1998-1.
            if matriculation_period < 19981:
                continue

            # El primer curso debe corresponder a un periodo
            # anterior al de matrícula.
            if first_course_period >= matriculation_period:
                continue

            # La regla aplica únicamente a programas de pregrado.
            if not self.academic_repository.is_undergraduate_program(
                program_code
            ):
                continue

            issues.append(
                QualityIssue(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    severity="ERROR",
                    message=(
                        "El estudiante tiene registrado un periodo "
                        "de PRIMER CURSO anterior al periodo de "
                        "MATRÍCULA en el mismo programa."
                    ),
                    filename=record.filename,
                    template_name=record.template_name,
                    sheet_name=record.sheet_name,
                    row_number=record.row_number,
                    fields=[
                        "AÑO",
                        "SEMESTRE",
                        "AÑO_PRIMER_CURSO",
                        "SEMESTRE_PRIMER_CURSO",
                        "ID_TIPO_DOCUMENTO",
                        "NUM_DOCUMENTO",
                        "PRO_CONSECUTIVO",
                    ],
                    values={
                        "ID_TIPO_DOCUMENTO": document_type,
                        "NUM_DOCUMENTO": document,
                        "PRO_CONSECUTIVO": program_code,
                        "AÑO": get_value(record, "AÑO"),
                        "SEMESTRE": get_value(record, "SEMESTRE"),
                        "AÑO_PRIMER_CURSO": get_value(
                            record,
                            "AÑO_PRIMER_CURSO",
                        ),
                        "SEMESTRE_PRIMER_CURSO": get_value(
                            record,
                            "SEMESTRE_PRIMER_CURSO",
                        ),
                    },
                )
            )

        return issues
