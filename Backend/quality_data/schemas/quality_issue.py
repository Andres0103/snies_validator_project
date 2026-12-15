
from dataclasses import dataclass, field
from typing import Any, Literal


@dataclass(frozen=True)
class QualityIssue:
    """
    Representa un hallazgo generado por una regla
    de calidad de datos.
    """

    rule_id: str
    rule_name: str
    severity: Literal["ERROR", "WARNING"]
    message: str

    filename: str
    template_name: str
    sheet_name: str
    row_number: int

    fields: list[str] = field(default_factory=list)
    values: dict[str, Any] = field(default_factory=dict)
