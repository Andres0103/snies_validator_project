import unicodedata
from typing import Any

from quality_data.context.data_record import DataRecord
from quality_data.context.load_context import LoadContext
from quality_data.repositories.academic_repository import AcademicRepository
from quality_data.rules.base_rule import BaseRule
from quality_data.schemas.quality_issue import QualityIssue


TEMPLATE_GRADUADO = "GRADUADO"


def normalize_text(value: Any) -> str:
    if value is None:
        return ""

    text = str(value).strip().upper()
    return unicodedata.normalize("NFKC", text)


def normalize_document(value: Any) -> str:
    if value is None:
        return ""

    if isinstance(value, float) and value.is_integer():
        return str(int(value))

    text = normalize_text(value)

    if text.endswith(".0") and text[:-2].isdigit():
        return text[:-2]

    return text


def normalize_numeric_code(value: Any) -> str:
    if value is None:
        return ""

    if isinstance(value, float) and value.is_integer():
        return str(int(value))

    text = normalize_text(value)

    if text.endswith(".0") and text[:-2].isdigit():
        return text[:-2]

    return text


def build_oracle_period(year: Any, semester: Any) -> str | None:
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


def get_value(record: DataRecord, *fields: str) -> Any:
    normalized_fields = {normalize_text(field) for field in fields}

    for key, value in record.values.items():
        if normalize_text(key) in normalized_fields:
            return value

    return None


class GraduadoInscritoProgramaPosteriorRule(BaseRule):
    rule_id = "RG_056"

    rule_name = (
        "Graduado con inscrito programa en un semestre posterior"
    )

    description = (
        "Verifica que una persona registrada como graduada "
        "no tenga una inscripción posterior en el mismo programa."
    )

    def __init__(self, academic_repository: AcademicRepository):
        self.academic_repository = academic_repository

    def validate(self, context: LoadContext) -> list[QualityIssue]:
        issues: list[QualityIssue] = []

        graduated_sheets = context.records_by_template.get(
            TEMPLATE_GRADUADO,
            {},
        )

        graduated_records = graduated_sheets.get("GRADUADO", [])

        for record in graduated_records:
            document_type = normalize_text(
                get_value(record, "ID_TIPO_DOCUMENTO")
            )

            document = normalize_document(
                get_value(record, "NUM_DOCUMENTO")
            )

            snies_program_code = normalize_numeric_code(
                get_value(
                    record,
                    "PRO_CONSECUTIVO",
                    "COD_PROGRAMA",
                    "COD_SNIES",
                )
            )

            graduation_period = build_oracle_period(
                get_value(record, "AÑO"),
                get_value(record, "SEMESTRE"),
            )

            if not all(
                [
                    document_type,
                    document,
                    snies_program_code,
                    graduation_period,
                ]
            ):
                continue

            has_inscrito_after_graduation = (
                self.academic_repository.has_inscrito_after_graduation(
                    document=document,
                    document_type=document_type,
                    snies_program_code=snies_program_code,
                    graduation_period=graduation_period,
                )
            )

            if not has_inscrito_after_graduation:
                continue

            issues.append(
                QualityIssue(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    severity="ERROR",
                    message=(
                        "La persona registrada como graduada tiene "
                        "una inscripción en el mismo programa "
                        "en un semestre posterior a su graduación."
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
                        "PERIODO_GRADUACION": graduation_period,
                    },
                )
            )

        return issues