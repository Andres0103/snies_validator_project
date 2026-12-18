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
    normalized_fields = {
        normalize_text(field)
        for field in fields
    }

    for key, value in record.values.items():
        if normalize_text(key) in normalized_fields:
            return value

    return None


class MatriculadoInscritoProgramaPosteriorRule(BaseRule):

    rule_id = "RM_062"

    rule_name = (
        "Matriculado con inscrito programa en un semestre posterior"
    )

    description = (
        "Identifica matriculados que registran una inscripción "
        "posterior en el mismo programa académico."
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

                    document = normalize_document(
                        get_value(record, "NUM_DOCUMENTO")
                    )

                    snies_program_code = normalize_document(
                        get_value(
                            record,
                            "PRO_CONSECUTIVO",
                            "CODIGO_PROGRAMA",
                            "COD_SNIES",
                        )
                    )

                    period = build_oracle_period(
                        get_value(record, "AÑO"),
                        get_value(record, "SEMESTRE"),
                    )

                    if not all([
                        document_type,
                        document,
                        snies_program_code,
                        period,
                    ]):
                        continue

                    # La matriz establece que aplica desde 1998-1.
                    if int(period.replace("-", "")) < 19981:
                        continue

                    has_inscrito_after = (
                        self.academic_repository
                        .has_inscrito_after_matriculation(
                            document=document,
                            document_type=document_type,
                            snies_program_code=snies_program_code,
                            period=period,
                        )
                    )

                    if not has_inscrito_after:
                        continue

                    issues.append(
                        QualityIssue(
                            rule_id=self.rule_id,
                            rule_name=self.rule_name,
                            severity="ERROR",
                            message=(
                                "El matriculado registra una inscripción "
                                "en el mismo programa en un periodo "
                                "posterior al de su matrícula."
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
                                "AÑO": get_value(record, "AÑO"),
                                "SEMESTRE": get_value(record, "SEMESTRE"),
                                "PERIODO_MATRICULA": period,
                            },
                        )
                    )

        return issues