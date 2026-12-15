
from typing import Any

from quality_data.context.data_record import DataRecord
from quality_data.context.load_context import LoadContext
from quality_data.rules.base_rule import BaseRule
from quality_data.schemas.quality_issue import QualityIssue


def get_value(record: DataRecord, field: str) -> Any:
    normalized_field = field.strip().upper()

    for key, value in record.values.items():
        if str(key).strip().upper() == normalized_field:
            return value

    return None


class GraduadoFechaGradoVaciaRule(BaseRule):

    rule_id = "RG_043"

    rule_name = "Graduado con fecha de grado vacía"

    description = (
        "Identifica los registros de graduados que no tienen "
        "registrada información en el campo FECHA_GRADO, "
        "el cual es obligatorio."
    )

    def validate(self, context: LoadContext) -> list[QualityIssue]:

        issues: list[QualityIssue] = []

        graduate_sheets = context.records_by_template.get(
            "GRADUADO",
            {},
        )

        graduate_records = graduate_sheets.get(
            "GRADUADO",
            [],
        )

        for record in graduate_records:

            fecha_grado = get_value(record, "FECHA_GRADO")

            if fecha_grado is not None and str(fecha_grado).strip():
                continue

            issues.append(
                QualityIssue(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    severity="ERROR",
                    message=(
                        "El graduado no tiene registrada la fecha "
                        "de grado en el campo FECHA_GRADO, "
                        "el cual es obligatorio."
                    ),
                    filename=record.filename,
                    template_name=record.template_name,
                    sheet_name=record.sheet_name,
                    row_number=record.row_number,
                    fields=["FECHA_GRADO"],
                    values={
                        "FECHA_GRADO": fecha_grado,
                    },
                )
            )

        return issues
