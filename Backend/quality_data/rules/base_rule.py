
from abc import ABC, abstractmethod

from quality_data.context.load_context import LoadContext
from quality_data.schemas.quality_issue import QualityIssue


class BaseRule(ABC):
    """
    Clase base para todas las reglas de calidad.
    """

    rule_id: str
    rule_name: str
    description: str

    @abstractmethod
    def validate(self, context: LoadContext) -> list[QualityIssue]:
        """
        Ejecuta la regla sobre el contexto de carga.

        Cada regla implementará su propia lógica
        y devolverá los hallazgos encontrados.
        """
        raise NotImplementedError
