
import logging

from quality_data.context.load_context import LoadContext
from quality_data.rules.base_rule import BaseRule
from quality_data.schemas.quality_issue import QualityIssue


logger = logging.getLogger(__name__)


class QualityValidationService:
    """
    Coordina la ejecución de las reglas de calidad.

    No contiene las condiciones particulares de cada regla.
    """

    def __init__(self, rules: list[BaseRule]):
        self.rules = rules

    def validate(self, context: LoadContext) -> list[QualityIssue]:
        """
        Ejecuta todas las reglas registradas sobre el contexto.
        """

        all_issues: list[QualityIssue] = []

        for rule in self.rules:

            try:
                logger.info(
                    "Ejecutando regla de calidad: %s",
                    rule.rule_id,
                )

                issues = rule.validate(context)

                all_issues.extend(issues)

                logger.info(
                    "Regla %s finalizada. Hallazgos: %s",
                    rule.rule_id,
                    len(issues),
                )

            except Exception:
                logger.exception(
                    "Error ejecutando la regla de calidad %s",
                    rule.rule_id,
                )

                raise

        return all_issues
