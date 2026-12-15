
import unicodedata
from typing import Any

from quality_data.context.data_record import DataRecord
from quality_data.context.load_context import LoadContext
from quality_data.repositories.academic_repository import AcademicRepository
from quality_data.rules.base_rule import BaseRule
from quality_data.schemas.quality_issue import QualityIssue


TEMPLATE_PRIMER_CURSO = "ESTUDIANTES_PRIMER_CURSO"
SHEET_PRIMER_CURSO = "ESTUDIANTE_PRIMER_CURSO"

TEMPLATE_MATRICULADO = "MATRICULADO"
SHEET_MATRICULADO = "MATRICULADO"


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
        normalized_semester = abs(
            int(float(str(semester).strip()))
        )
    except (ValueError, TypeError, AttributeError):
        return None

    if normalized_year < 1900:
        return None

    if normalized_semester not in (1, 2):
        return None

    return normalized_year * 10 + normalized_semester


def build_record_key(record: DataRecord) -> tuple | None:

    document_type = normalize_text(
        get_value(record, "ID_TIPO_DOCUMENTO")
    )

    document = normalize_document(
        get_value(record, "NUM_DOCUMENTO")
    )

    program_code = normalize_numeric_code(
        get_value(record, "PRO_CONSECUTIVO")
    )

    period = build_period(
        get_value(record, "AÑO"),
        get_value(record, "SEMESTRE"),
    )

    if not all([
        document_type,
        document,
        program_code,
        period,
    ]):
        return None

    return (
        document_type,
        document,
        program_code,
        period,
    )


class PrimerCursoSinMatriculadoRule(BaseRule):

    rule_id = "RS_006"

    rule_name = "Estudiante de primer curso sin matriculado"

    description = (
        "Identifica estudiantes de primer curso que no tienen "
        "un registro de matrícula en el mismo periodo y programa."
    )

    def __init__(self, academic_repository: AcademicRepository):
        self.academic_repository = academic_repository

    def validate(self, context: LoadContext) -> list[QualityIssue]:

        issues: list[QualityIssue] = []

        # Obtener los registros de matrícula.
        matriculado_sheets = context.records_by_template.get(
            TEMPLATE_MATRICULADO,
            {},
        )

        matriculado_records = matriculado_sheets.get(
            SHEET_MATRICULADO,
            [],
        )

        # Construir un conjunto para consultar las matrículas
        # de manera eficiente, sin recorrerlas por cada primer curso.
        matriculados_keys = set()

        for matriculado in matriculado_records:

            matriculado_key = build_record_key(matriculado)

            if matriculado_key is not None:
                matriculados_keys.add(matriculado_key)

        # Obtener los registros de primer curso.
        primer_curso_sheets = context.records_by_template.get(
            TEMPLATE_PRIMER_CURSO,
            {},
        )

        primer_curso_records = primer_curso_sheets.get(
            SHEET_PRIMER_CURSO,
            [],
        )

        for record in primer_curso_records:

            record_key = build_record_key(record)

            if record_key is None:
                continue

            document_type, document, program_code, period = record_key

            # La regla aplica desde 1998-1.
            if period < 19981:
                continue

            # Si existe matrícula en el mismo periodo y programa,
            # el registro de primer curso es consistente.
            if record_key in matriculados_keys:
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
                        "El estudiante tiene registrado PRIMER CURSO "
                        "pero no existe un registro de MATRICULADO "
                        "para el mismo periodo y programa."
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
                    },
                )
            )

        return issues
