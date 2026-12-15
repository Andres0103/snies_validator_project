from decimal import Decimal, InvalidOperation
from typing import Any
from quality_data.context.load_context import LoadContext
from quality_data.rules.base_rule import BaseRule
from quality_data.schemas.quality_issue import QualityIssue

from quality_data.rules.academic.academic_record_utils import (
    normalize_text,
    get_value,
)


def normalize_decimal(value: Any) -> Decimal | None:
    """
    Convierte el valor recibido a Decimal.

    Admite valores numéricos de Excel y cadenas
    numéricas con punto o coma decimal.

    Retorna None cuando el valor está vacío o
    no puede interpretarse como número.
    """
    if value is None or isinstance(value, bool):
        return None

    if isinstance(value, Decimal):
        return value

    text = str(value).strip()

    if not text:
        return None

    if "," in text and "." not in text:
        text = text.replace(",", ".")

    try:
        return Decimal(text)
    except InvalidOperation:
        return None


class MatriculadoDerechosMatriculaInvalidoRule(BaseRule):
    """
    Verifica que el valor de los derechos de matrícula
    de cada registro de MATRICULADO sea mayor que cero.

    Los valores menores o iguales a cero generan
    un hallazgo de calidad.
    """

    rule_id = "RM_001"

    rule_name = (
        "Matriculado con valor de los derechos " "de matrícula menor o igual a 0"
    )

    description = (
        "Verifica que el campo VALOR_DERECHOS_MATRÍCULA "
        "contenga un valor numérico mayor que cero."
    )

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

                    raw_value = get_value(
                        record,
                        "VALOR_DERECHOS_MATRÍCULA",
                        "VALOR_DERECHOS_MATRICULA",
                    )

                    value = normalize_decimal(raw_value)

                    # Los vacíos y valores no interpretables
                    # corresponden a otras validaciones.
                    if value is None:
                        continue

                    if value > Decimal("0"):
                        continue

                    issues.append(
                        QualityIssue(
                            rule_id=self.rule_id,
                            rule_name=self.rule_name,
                            severity="ERROR",
                            message=(
                                "El valor de los derechos de matrícula "
                                "debe ser mayor que cero. Se encontró "
                                "un valor menor o igual a cero."
                            ),
                            filename=record.filename,
                            template_name=record.template_name,
                            sheet_name=record.sheet_name,
                            row_number=record.row_number,
                            fields=[
                                "VALOR_DERECHOS_MATRÍCULA",
                            ],
                            values={
                                "VALOR_DERECHOS_MATRÍCULA": raw_value,
                            },
                        )
                    )

        return issues
