import math
from typing import Any

from quality_data.context.load_context import LoadContext
from quality_data.rules.base_rule import BaseRule
from quality_data.schemas.quality_issue import QualityIssue


TEMPLATE_GRADUADO = "GRADUADO"
FIELD_NUM_FOLIO = "NUM_FOLIO"


def is_empty(value: Any) -> bool:
    """
    Determina si un valor está vacío.

    Considera vacíos:
    - None
    - Cadenas vacías o con espacios.
    - Valores numéricos NaN.
    """
    if value is None:
        return True

    if isinstance(value, str):
        return not value.strip()

    if isinstance(value, float):
        return math.isnan(value)

    return False


class GraduadoNumFolioVacioRule(BaseRule):
    rule_id = "RG_045"

    rule_name = "Graduado con número de folio vacío"

    description = (
        "Identifica registros de la plantilla GRADUADO "
        "que no tienen información en el campo NUM_FOLIO."
    )

    def validate(self, context: LoadContext) -> list[QualityIssue]:
        issues: list[QualityIssue] = []

        graduated_sheets = context.records_by_template.get(
            TEMPLATE_GRADUADO,
            {},
        )

        for records in graduated_sheets.values():
            for record in records:
                num_folio = record.values.get(FIELD_NUM_FOLIO)

                if not is_empty(num_folio):
                    continue

                issues.append(
                    QualityIssue(
                        rule_id=self.rule_id,
                        rule_name=self.rule_name,
                        severity="ERROR",
                        message=(
                            "El registro del graduado no tiene "
                            "información en el campo NUM_FOLIO."
                        ),
                        filename=record.filename,
                        template_name=record.template_name,
                        sheet_name=record.sheet_name,
                        row_number=record.row_number,
                        fields=[FIELD_NUM_FOLIO],
                        values={
                            FIELD_NUM_FOLIO: num_folio,
                        },
                    )
                )

        return issues