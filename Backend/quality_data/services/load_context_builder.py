
from pathlib import Path

import openpyxl

from quality_data.context.data_extractor import extract_records
from quality_data.context.file_metadata import FileMetadata
from quality_data.context.load_context import LoadContext


def build_load_context(
    load_id: str,
    files: list[dict],
) -> LoadContext:
    """
    Construye el contexto consolidado de una solicitud.

    Cada elemento de files debe contener:

        filename: nombre del archivo original.
        input_path: ruta del Excel original.
        template_name: plantilla identificada.
        total_errors: cantidad de errores de validación.
        total_warnings: cantidad de advertencias.
        marked_filename: nombre del archivo marcado.

    Los fallos de extracción de un archivo no impiden
    procesar los demás.
    """

    context = LoadContext(load_id=load_id)

    for file_info in files:

        filename = file_info["filename"]
        input_path = Path(file_info["input_path"])
        template_name = file_info.get("template_name")

        total_errors = file_info.get("total_errors", 0)
        total_warnings = file_info.get("total_warnings", 0)
        marked_filename = file_info.get("marked_filename")

        # Sin una plantilla identificada no podemos
        # clasificar los registros de forma confiable.
        if template_name is None:

            context.add_file(
                FileMetadata(
                    filename=filename,
                    template_name=None,
                    status="PLANTILLA_NO_IDENTIFICADA",
                    total_errors=total_errors,
                    total_warnings=total_warnings,
                    marked_filename=marked_filename,
                )
            )

            continue

        workbook = None

        try:

            if not input_path.is_file():
                raise FileNotFoundError(
                    f"No existe el archivo original: {input_path}"
                )

            workbook = openpyxl.load_workbook(
                input_path,
                data_only=False,
            )

            records = extract_records(
                workbook=workbook,
                filename=filename,
                template_name=template_name,
            )

            # Incorporar los registros al contexto.
            for record in records:
                context.add_record(record)

            file_metadata = FileMetadata(
                filename=filename,
                template_name=template_name,
                status="EXTRAIDO",
                total_rows=len(records),
                total_errors=total_errors,
                total_warnings=total_warnings,
                marked_filename=marked_filename,
            )

        except Exception as error:

            file_metadata = FileMetadata(
                filename=filename,
                template_name=template_name,
                status="ERROR_EXTRACCION",
                total_errors=total_errors,
                total_warnings=total_warnings,
                marked_filename=marked_filename,
                extraction_error=str(error),
            )

        finally:

            if workbook is not None:
                workbook.close()

        context.add_file(file_metadata)

    return context
