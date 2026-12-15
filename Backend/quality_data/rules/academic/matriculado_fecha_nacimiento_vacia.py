
import unicodedata
from typing import Any

from quality_data.context.data_record import DataRecord
from quality_data.context.load_context import LoadContext
from quality_data.rules.base_rule import BaseRule
from quality_data.schemas.quality_issue import QualityIssue


TEMPLATE_MATRICULADO = "MATRICULADO"
SHEET_MATRICULADO = "MATRICULADO"

TEMPLATE_PARTICIPANTE = "PARTICIPANTE"
SHEET_PARTICIPANTE = "PARTICIPANTE"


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


def get_value(record: DataRecord, field: str) -> Any:
    normalized_field = normalize_text(field)

    for key, value in record.values.items():
        if normalize_text(key) == normalized_field:
            return value

    return None


def is_empty(value: Any) -> bool:
    return value is None or (
        isinstance(value, str) and not value.strip()
    )


def build_person_key(
    document_type: Any,
    document: Any,
) -> tuple[str, str] | None:

    normalized_type = normalize_text(document_type)
    normalized_document = normalize_document(document)

    if not normalized_type or not normalized_document:
        return None

    return normalized_type, normalized_document


class MatriculadoFechaNacimientoVaciaRule(BaseRule):

    rule_id = "RM_019"

    rule_name = "Matriculado con fecha de nacimiento vacía"

    description = (
        "Verifica que el participante asociado al registro "
        "de matriculado tenga registrada su fecha de nacimiento."
    )

    def validate(self, context: LoadContext) -> list[QualityIssue]:

        issues: list[QualityIssue] = []

        # Obtener los registros de participantes.
        participant_sheets = context.records_by_template.get(
            TEMPLATE_PARTICIPANTE,
            {},
        )

        participant_records = participant_sheets.get(
            SHEET_PARTICIPANTE,
            [],
        )

        # Construir índice de participantes por tipo y documento.
        participants_by_document = {}

        for participant in participant_records:

            person_key = build_person_key(
                get_value(participant, "ID_TIPO_DOCUMENTO"),
                get_value(participant, "NUM_DOCUMENTO"),
            )

            if person_key is None:
                continue

            participants_by_document[person_key] = participant

        # Obtener los registros de matriculados.
        matriculado_sheets = context.records_by_template.get(
            TEMPLATE_MATRICULADO,
            {},
        )

        matriculado_records = matriculado_sheets.get(
            SHEET_MATRICULADO,
            [],
        )

        for matriculado in matriculado_records:

            person_key = build_person_key(
                get_value(matriculado, "ID_TIPO_DOCUMENTO"),
                get_value(matriculado, "NUM_DOCUMENTO"),
            )

            if person_key is None:
                continue

            participant = participants_by_document.get(person_key)

            # Si no existe participante, esta regla no aplica.
            if participant is None:
                continue

            birth_date = get_value(
                participant,
                "FECHA_NACIMIENTO",
            )

            if not is_empty(birth_date):
                continue

            issues.append(
                QualityIssue(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    severity="ERROR",
                    message=(
                        "El matriculado no tiene registrada "
                        "la fecha de nacimiento en la plantilla "
                        "PARTICIPANTE."
                    ),
                    filename=matriculado.filename,
                    template_name=matriculado.template_name,
                    sheet_name=matriculado.sheet_name,
                    row_number=matriculado.row_number,
                    fields=[
                        "ID_TIPO_DOCUMENTO",
                        "NUM_DOCUMENTO",
                        "FECHA_NACIMIENTO",
                    ],
                    values={
                        "ID_TIPO_DOCUMENTO": person_key[0],
                        "NUM_DOCUMENTO": person_key[1],
                        "FECHA_NACIMIENTO": birth_date,
                    },
                )
            )

        return issues
