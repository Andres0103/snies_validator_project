
from dataclasses import dataclass, field

from quality_data.context.data_record import DataRecord
from quality_data.context.file_metadata import FileMetadata


@dataclass
class LoadContext:
    """
    Representa el contexto consolidado de una solicitud
    que contiene uno o varios archivos Excel.
    """

    load_id: str

    files: list[FileMetadata] = field(default_factory=list)

    records_by_template: dict[
        str,
        dict[str, list[DataRecord]]
    ] = field(default_factory=dict)

    def add_file(self, file_metadata: FileMetadata) -> None:
        """
        Agrega los metadatos de un archivo al contexto.
        """
        self.files.append(file_metadata)

    def add_record(self, record: DataRecord) -> None:
        """
        Agrega un registro conservando su organización
        por plantilla y hoja.
        """

        template_name = record.template_name
        sheet_name = record.sheet_name

        if template_name not in self.records_by_template:
            self.records_by_template[template_name] = {}

        if sheet_name not in self.records_by_template[template_name]:
            self.records_by_template[template_name][sheet_name] = []

        self.records_by_template[template_name][sheet_name].append(record)

    @property
    def total_files(self) -> int:
        """
        Retorna la cantidad de archivos registrados.
        """
        return len(self.files)

    @property
    def total_records(self) -> int:
        """
        Retorna la cantidad total de registros extraídos.
        """
        return sum(
            len(records)
            for sheets in self.records_by_template.values()
            for records in sheets.values()
        )
