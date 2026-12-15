
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class DataRecord:
    """
    Representa un registro extraído de una hoja de Excel.

    Además de los valores de la fila, conserva la información
    necesaria para identificar su origen.
    """

    values: dict[str, Any]

    filename: str
    template_name: str
    sheet_name: str
    row_number: int
