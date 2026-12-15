
import logging

from pathlib import Path

from quality_data.services.load_context_builder import build_load_context

logger = logging.getLogger(__name__)


def build_context_from_processed_files(
    validation_id: str,
    original_files: list[dict],
    file_summaries: list[dict],
):
    """
    Construye el contexto consolidado de una validación.

    Combina:
    - Las rutas originales del manifiesto.
    - Los resultados de validación de cada archivo.

    Los archivos que no llegaron a procesarse no se incorporan
    al contexto.
    """

    # Indexar los archivos originales por nombre.
    original_files_by_name = {
        item["nombre_archivo"]: item
        for item in original_files
    }

    context_files = []

    for summary in file_summaries:

        filename = summary["nombre_archivo"]

        original_file = original_files_by_name.get(filename)

        if original_file is None:

            logger.warning(
                "No se encontró el archivo original de %s "
                "en la validación %s.",
                filename,
                validation_id,
            )

            continue

        context_files.append(
            {
                "filename": filename,
                "input_path": str(Path(original_file["ruta"])),
                "template_name": summary.get("plantilla"),
                "total_errors": summary.get("total_errores", 0),
                "total_warnings": summary.get("total_advertencias", 0),
                "marked_filename": summary.get("archivo_marcado"),
            }
        )

    logger.info(
        "Construyendo contexto de la validación %s. "
        "Archivos procesados: %s.",
        validation_id,
        len(context_files),
    )

    return build_load_context(
        load_id=validation_id,
        files=context_files,
    )
