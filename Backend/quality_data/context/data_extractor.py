
from openpyxl.workbook.workbook import Workbook

from excel.reader import iter_data_sheets, read_headers
from quality_data.context.data_record import DataRecord


def _has_value(value: object) -> bool:
    """
    Determina si una celda contiene información.

    Considera vacíos los valores None y las cadenas
    que contienen solamente espacios.
    """
    return value is not None and not (
        isinstance(value, str) and not value.strip()
    )


def _normalize_header(value: str) -> str:
    """
    Normaliza un encabezado para detectar duplicados.
    """
    return " ".join(value.strip().upper().split())


def extract_records(
    workbook: Workbook,
    filename: str,
    template_name: str,
) -> list[DataRecord]:
    """
    Extrae los registros de las hojas de datos de un Excel.

    Los registros se construyen utilizando los encabezados
    de la primera fila y conservan su procedencia.

    Args:
        workbook:
            Libro Excel abierto con openpyxl.

        filename:
            Nombre del archivo original.

        template_name:
            Nombre de la plantilla previamente identificada.

    Returns:
        Lista de registros extraídos.

    Raises:
        ValueError:
            Si una hoja tiene encabezados vacíos, duplicados
            o no tiene encabezados interpretables.
    """

    records: list[DataRecord] = []

    worksheets = iter_data_sheets(workbook)

    for worksheet in worksheets:

        headers = read_headers(worksheet)

        if not headers:
            raise ValueError(
                f"La hoja '{worksheet.title}' no contiene encabezados."
            )

        header_names = [
            header.column_name
            for header in headers
        ]

        normalized_headers = [
            _normalize_header(name)
            for name in header_names
        ]

        if any(not name for name in normalized_headers):
            raise ValueError(
                f"La hoja '{worksheet.title}' contiene encabezados vacíos."
            )

        if len(normalized_headers) != len(set(normalized_headers)):
            raise ValueError(
                f"La hoja '{worksheet.title}' contiene encabezados duplicados."
            )

        for row_number in range(2, worksheet.max_row + 1):

            values = {}

            for header in headers:

                value = worksheet.cell(
                    row=row_number,
                    column=header.cell.column
                ).value

                values[header.column_name] = value

            # No incorporar filas completamente vacías.
            if not any(_has_value(value) for value in values.values()):
                continue

            record = DataRecord(
                values=values,
                filename=filename,
                template_name=template_name,
                sheet_name=worksheet.title,
                row_number=row_number
            )

            records.append(record)

    return records
