
from typing import Any
import unicodedata

from quality_data.context.data_record import DataRecord
from quality_data.context.load_context import LoadContext
from quality_data.rules.base_rule import BaseRule
from quality_data.schemas.quality_issue import QualityIssue


TEMPLATE_GRADUADO = "GRADUADO"


def normalize_text(value: Any) -> str:
    if value is None:
        return ""

    return unicodedata.normalize(
        "NFKC",
        str(value).strip().upper(),
    )


def get_value(record: DataRecord, field: str) -> Any:
    normalized_field = normalize_text(field)

    for key, value in record.values.items():
        if normalize_text(key) == normalized_field:
            return value

    return None


class GraduadoActaGradoVaciaRule(BaseRule):

    rule_id = "RG_041"

    rule_name = "Graduado con acta de grado vacía"

    description = (
        "Identifica los registros de graduados que no tienen "
        "información en el campo NUM_ACTA_GRADO, "
        "el cual es obligatorio."
    )

    def validate(self, context: LoadContext) -> list[QualityIssue]:

        issues: list[QualityIssue] = []

        graduate_sheets = context.records_by_template.get(
            TEMPLATE_GRADUADO,
            {},
        )

        graduate_records = graduate_sheets.get(
            TEMPLATE_GRADUADO,
            [],
        )

        for record in graduate_records:

            acta_grado = get_value(record, "NUM_ACTA_GRADO")

            # Un valor nulo, vacío o compuesto únicamente
            # por espacios se considera vacío.
            if acta_grado is not None and str(acta_grado).strip():
                continue

            issues.append(
                QualityIssue(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    severity="ERROR",
                    message=(
                        "El graduado no tiene registrado el número "
                        "del acta de grado en el campo NUM_ACTA_GRADO, "
                        "el cual es obligatorio."
                    ),
                    filename=record.filename,
                    template_name=record.template_name,
                    sheet_name=record.sheet_name,
                    row_number=record.row_number,
                    fields=[
                        "NUM_ACTA_GRADO",
                    ],
                    values={
                        "NUM_ACTA_GRADO": acta_grado,
                    },
                )
            )

        return issues
