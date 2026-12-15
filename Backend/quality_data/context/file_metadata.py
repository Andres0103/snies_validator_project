
from dataclasses import dataclass


@dataclass(frozen=True)
class FileMetadata:
    """
    Contiene los metadatos de un archivo Excel
    que hace parte de una solicitud de validación.
    """

    filename: str
    template_name: str | None

    status: str

    total_rows: int = 0
    total_errors: int = 0
    total_warnings: int = 0

    marked_filename: str | None = None


from dataclasses import dataclass


@dataclass(frozen=True)
class FileMetadata:
    """
    Contiene los metadatos de un archivo Excel
    que hace parte de una solicitud de validación.
    """

    filename: str
    template_name: str | None
    status: str

    total_rows: int = 0
    total_errors: int = 0
    total_warnings: int = 0

    marked_filename: str | None = None
    extraction_error: str | None = None
