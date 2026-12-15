import unicodedata
from typing import Any

from quality_data.context.data_record import DataRecord
from quality_data.context.load_context import LoadContext
from quality_data.repositories.academic_repository import AcademicRepository
from quality_data.rules.base_rule import BaseRule
from quality_data.schemas.quality_issue import QualityIssue


def normalize_text(value: Any) -> str:
    """
    Normaliza textos para comparar ignorando
    mayúsculas, espacios y tildes.
    """
    if value is None:
        return ""

    text = str(value).strip().upper()
    text = unicodedata.normalize("NFKD", text)

    return "".join(
        character
        for character in text
        if not unicodedata.combining(character)
    )


def normalize_numeric_code(value: Any) -> str:
    """
    Normaliza códigos numéricos provenientes de Excel.
    Evita conservar el sufijo .0 cuando Excel entrega
    un código como número decimal.
    """
    if value is None:
        return ""

    if isinstance(value, float) and value.is_integer():
        return str(int(value))

    text = str(value).strip()

    if text.endswith(".0") and text[:-2].isdigit():
        return text[:-2]

    return text


def get_value(record: DataRecord, field: str) -> Any:
    """
    Obtiene un campo ignorando diferencias de
    mayúsculas, espacios y tildes en el encabezado.
    """
    normalized_field = normalize_text(field)

    for key, value in record.values.items():
        if normalize_text(key) == normalized_field:
            return value

    return None


def is_period_from_2010(year: Any, semester: Any) -> bool:
    """
    Comprueba que el periodo sea igual o posterior
    a 2010-1.
    """
    try:
        normalized_year = int(float(str(year).strip()))
        normalized_semester = int(float(str(semester).strip()))
    except (ValueError, TypeError, AttributeError):
        return False

    if normalized_year < 2010:
        return False

    if normalized_semester not in {1, 2}:
        return False

    return True


class GraduadoPregradoSaberProVacioRule(BaseRule):

    rule_id = "RG_011"

    rule_name = "Graduado de pregrado con prueba SABER PRO vacía"

    description = (
        "Identifica graduados de programas de pregrado, "
        "desde el periodo 2010-1, que no tienen registrada "
        "información en el campo SNP_SABER_PRO."
    )

    def __init__(self, academic_repository: AcademicRepository):
        self.academic_repository = academic_repository

    def validate(self, context: LoadContext) -> list[QualityIssue]:

        issues: list[QualityIssue] = []

        # La matriz identifica la plantilla como GRADUADO.
        # Se admite también GRADUADOS para tolerar esa
        # variación en el nombre de la plantilla.
        graduate_records = []

        for template_name, sheets in context.records_by_template.items():

            if normalize_text(template_name) not in {
                "GRADUADO",
                "GRADUADOS",
            }:
                continue

            for sheet_name, records in sheets.items():

                if normalize_text(sheet_name) not in {
                    "GRADUADO",
                    "GRADUADOS",
                }:
                    continue

                graduate_records.extend(records)

        if not graduate_records:
            return issues

        for record in graduate_records:

            year = get_value(record, "AÑO")
            semester = get_value(record, "SEMESTRE")

            # La regla solo aplica desde 2010-1.
            if not is_period_from_2010(year, semester):
                continue

            snies_program_code = normalize_numeric_code(
                get_value(record, "PRO_CONSECUTIVO")
            )

            if not snies_program_code:
                continue

            raw_saber_pro = get_value(record, "SNP_SABER_PRO")

            # Un valor con espacios también se considera vacío.
            if raw_saber_pro is not None and str(raw_saber_pro).strip():
                continue

            is_undergraduate = (
                self.academic_repository.is_undergraduate_program(
                    snies_program_code=snies_program_code,
                )
            )

            if not is_undergraduate:
                continue

            issues.append(
                QualityIssue(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    severity="ERROR",
                    message=(
                        "El graduado pertenece a un programa de pregrado "
                        "y no tiene registrada la información de la prueba "
                        "SABER PRO en el campo SNP_SABER_PRO."
                    ),
                    filename=record.filename,
                    template_name=record.template_name,
                    sheet_name=record.sheet_name,
                    row_number=record.row_number,
                    fields=[
                        "AÑO",
                        "SEMESTRE",
                        "PRO_CONSECUTIVO",
                        "SNP_SABER_PRO",
                    ],
                    values={
                        "AÑO": year,
                        "SEMESTRE": semester,
                        "PRO_CONSECUTIVO": snies_program_code,
                        "TIPO_PROGRAMA": "PREGRADO",
                        "SNP_SABER_PRO": raw_saber_pro,
                    },
                )
            )

        return issues