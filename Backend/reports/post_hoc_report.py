"""Reporte Excel de la validación post-hoc: resumen y detalle de incidencias."""

from __future__ import annotations

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

from validators.post_hoc_validator import SheetValidationResult


HEADER_FILL = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
HEADER_FONT = Font(color="FFFFFF", bold=True)
ERROR_FILL = PatternFill(start_color="FCE4E4", end_color="FCE4E4", fill_type="solid")
WARNING_FILL = PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid")
BOLD_FONT = Font(bold=True)

# Evita que el cálculo de ancho inspeccione decenas de miles de filas.
# El ancho máximo permitido sigue siendo el mismo que en la versión original.
MAX_COLUMN_WIDTH = 70
MIN_COLUMN_WIDTH = 10


def _style_header(ws, row: int = 1) -> None:
    """Aplica el formato de encabezado a una fila."""
    for cell in ws[row]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT


def _autosize(ws, *, max_data_row: int | None = None) -> None:
    """Calcula los anchos de columna en una sola pasada.

    max_data_row permite limitar el cálculo a las filas que contienen datos.
    El ancho final se mantiene entre MIN_COLUMN_WIDTH y MAX_COLUMN_WIDTH.
    """
    last_row = max_data_row if max_data_row is not None else ws.max_row
    if last_row < 1:
        return

    widths = [0] * ws.max_column

    for row in ws.iter_rows(min_row=1, max_row=last_row, values_only=True):
        for index, value in enumerate(row):
            if value is not None:
                # No es necesario medir más: el ancho final está limitado a 70.
                text_length = min(len(str(value)), MAX_COLUMN_WIDTH - 2)
                if text_length > widths[index]:
                    widths[index] = text_length

    for index, length in enumerate(widths, start=1):
        column_letter = ws.cell(row=1, column=index).column_letter
        ws.column_dimensions[column_letter].width = min(
            max(length + 2, MIN_COLUMN_WIDTH), MAX_COLUMN_WIDTH
        )


def build_post_hoc_report(
    all_results: dict[str, list[SheetValidationResult]],
) -> Workbook:
    """Construye un libro Excel con el resumen y el detalle de incidencias.

    La hoja ``Detalle`` se construye usando un contador de filas. Así se evita
    consultar ``detail_ws.max_row`` en cada incidencia, operación costosa en
    reportes con decenas de miles de registros.
    """
    wb = Workbook()
    summary_ws = wb.active
    summary_ws.title = "Resumen"
    summary_ws.append(
        [
            "Archivo",
            "Hoja",
            "Filas con datos",
            "Errores",
            "Advertencias",
            "Columnas con comentario ambiguo",
        ]
    )
    _style_header(summary_ws)

    detail_ws = wb.create_sheet("Detalle")
    detail_ws.append(
        [
            "Archivo",
            "Hoja",
            "Fila (Excel)",
            "Columna",
            "Valor",
            "Severidad",
            "Mensaje",
        ]
    )
    _style_header(detail_ws)

    total_errors = 0
    total_warnings = 0
    detail_row = 1

    # Los anchos de Detalle se calculan incrementalmente mientras se escriben
    # las filas, evitando una segunda lectura completa de la hoja.
    detail_widths = [0] * 7

    for filename, sheet_results in all_results.items():
        for sheet_result in sheet_results:
            errors = sum(
                1 for issue in sheet_result.issues if issue.severity == "error"
            )
            warnings = sum(
                1 for issue in sheet_result.issues if issue.severity == "warning"
            )
            total_errors += errors
            total_warnings += warnings

            summary_ws.append(
                [
                    filename,
                    sheet_result.sheet_name,
                    sheet_result.total_rows,
                    errors,
                    warnings,
                    ", ".join(sheet_result.columns_needing_review) or "(ninguna)",
                ]
            )

            for issue in sheet_result.issues:
                values = [
                    filename,
                    issue.sheet,
                    issue.row,
                    issue.column_name,
                    str(issue.value) if issue.value is not None else "",
                    "Error" if issue.severity == "error" else "Advertencia",
                    issue.message,
                ]

                detail_row += 1
                fill = ERROR_FILL if issue.severity == "error" else WARNING_FILL

                for column_index, value in enumerate(values, start=1):
                    cell = detail_ws.cell(
                        row=detail_row,
                        column=column_index,
                        value=value,
                    )
                    cell.fill = fill

                    if value is not None:
                        text_length = min(len(str(value)), MAX_COLUMN_WIDTH - 2)
                        width_index = column_index - 1
                        if text_length > detail_widths[width_index]:
                            detail_widths[width_index] = text_length

    summary_ws.append([])
    summary_ws.append(["TOTAL", "", "", total_errors, total_warnings, ""])

    # La fila TOTAL es la última fila de Resumen.
    for cell in summary_ws[summary_ws.max_row]:
        cell.font = BOLD_FONT

    _autosize(summary_ws)

    # Asignar los anchos calculados durante la escritura, sin recorrer Detalle.
    for column_index, length in enumerate(detail_widths, start=1):
        column_letter = detail_ws.cell(row=1, column=column_index).column_letter
        detail_ws.column_dimensions[column_letter].width = min(
            max(length + 2, MIN_COLUMN_WIDTH), MAX_COLUMN_WIDTH
        )

    return wb
