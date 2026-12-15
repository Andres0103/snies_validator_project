"""Marca visualmente los errores y advertencias encontrados en un Excel."""

from __future__ import annotations

from collections import defaultdict

from openpyxl.comments import Comment
from openpyxl.styles import PatternFill
from openpyxl.workbook.workbook import Workbook
from openpyxl.cell.cell import MergedCell

from excel.reader import read_headers
from validators.post_hoc_validator import SheetValidationResult


ERROR_FILL = PatternFill(fill_type="solid", fgColor="FCE4E4")
WARNING_FILL = PatternFill(fill_type="solid", fgColor="FFF2CC")
MARKER_COMMENT = "VALIDACIÓN SNIES"


def _cell_rgb(cell) -> str | None:
    """Obtiene el RGB de relleno de una celda, si está disponible."""
    color = cell.fill.fgColor
    if color.type == "rgb" and color.rgb:
        return color.rgb[-6:].upper()
    return None


def _clear_previous_markers(workbook: Workbook) -> None:
    """Retira marcas previas inspeccionando solo celdas materializadas."""
    generated_fill_colors = {"FCE4E4", "FFF2CC"}

    for ws in workbook.worksheets:
        for cell in ws._cells.values():
            if isinstance(cell, MergedCell):
                continue

            if cell.fill.fill_type == "solid" and _cell_rgb(cell) in generated_fill_colors:
                cell.fill = PatternFill(fill_type=None)

            if cell.comment and MARKER_COMMENT in cell.comment.text:
                previous_text = cell.comment.text.split(MARKER_COMMENT, 1)[0].strip()
                if previous_text:
                    cell.comment = Comment(
                        previous_text,
                        cell.comment.author or "Usuario",
                    )
                else:
                    cell.comment = None


def mark_workbook(
    workbook: Workbook,
    results: list[SheetValidationResult],
) -> Workbook:
    """Marca celdas con incidencias y agrega una nota a cada celda afectada.

    Los errores tienen prioridad sobre las advertencias. Todas las celdas
    afectadas reciben un comentario, sin límite por hoja. Si una celda tiene
    varias incidencias, sus explicaciones se consolidan en una sola nota.
    """
    _clear_previous_markers(workbook)

    for sheet_result in results:
        if sheet_result.sheet_name not in workbook.sheetnames:
            continue

        ws = workbook[sheet_result.sheet_name]
        headers = read_headers(ws)
        column_letters = {
            header.column_name: header.column_letter
            for header in headers
        }

        issues_by_cell = defaultdict(list)
        for issue in sheet_result.issues:
            column_letter = column_letters.get(issue.column_name)
            if column_letter is None or issue.row < 1:
                continue
            issues_by_cell[f"{column_letter}{issue.row}"].append(issue)

        for coordinate, issues in issues_by_cell.items():
            cell = ws[coordinate]
            if isinstance(cell, MergedCell):
                continue

            has_error = any(
                str(issue.severity).lower() == "error"
                for issue in issues
            )
            cell.fill = ERROR_FILL if has_error else WARNING_FILL

            messages = []
            for issue in issues:
                severity = (
                    "ERROR"
                    if str(issue.severity).lower() == "error"
                    else "ADVERTENCIA"
                )
                message = (issue.message or "").strip()
                severity_prefix = f"{severity}:"
                if message.casefold().startswith(severity_prefix.casefold()):
                    message = message[len(severity_prefix):].lstrip()
                messages.append(f"{severity}: {message}")

            generated_comment = f"{MARKER_COMMENT}\n" + "\n".join(messages)
            previous_comment = ""
            if cell.comment and cell.comment.text:
                previous_comment = "\n".join(
                    line
                    for line in cell.comment.text.splitlines()
                    if MARKER_COMMENT not in line
                ).strip()

            comment_text = (
                f"{previous_comment}\n\n{generated_comment}"
                if previous_comment
                else generated_comment
            )
            comment = Comment(comment_text, "Validador SNIES")
            comment.width = 420
            comment.height = 180
            cell.comment = comment

    return workbook
