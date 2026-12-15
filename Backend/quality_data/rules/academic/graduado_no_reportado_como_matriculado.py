from quality_data.context.load_context import LoadContext
from quality_data.repositories.academic_repository import AcademicRepository
from quality_data.rules.base_rule import BaseRule
from quality_data.schemas.quality_issue import QualityIssue

from quality_data.rules.academic.academic_record_utils import (
    normalize_text,
    normalize_document,
    get_value,
)


class GraduadoNoReportadoComoMatriculadoRule(BaseRule):

    rule_id = "RG_003"

    rule_name = "Graduado no se encuentra reportado como matriculado"

    description = (
        "Identifica graduados que no tienen ningún registro "
        "de matrícula en el mismo programa académico."
    )

    def __init__(self, academic_repository: AcademicRepository):
        self.academic_repository = academic_repository

    def validate(self, context: LoadContext) -> list[QualityIssue]:

        issues: list[QualityIssue] = []

        for template_name, sheets in context.records_by_template.items():

            if "GRADUAD" not in normalize_text(template_name):
                continue

            for sheet_name, records in sheets.items():

                if "GRADUAD" not in normalize_text(sheet_name):
                    continue

                for record in records:

                    document_type = normalize_text(
                        get_value(record, "ID_TIPO_DOCUMENTO")
                    )

                    document = normalize_document(get_value(record, "NUM_DOCUMENTO"))

                    snies_program_code = normalize_document(
                        get_value(
                            record,
                            "PRO_CONSECUTIVO",
                            "CODIGO_PROGRAMA",
                        )
                    )

                    # Los campos faltantes corresponden
                    # a validaciones estructurales diferentes.
                    if not all(
                        [
                            document_type,
                            document,
                            snies_program_code,
                        ]
                    ):
                        continue

                    has_matriculation = (
                        self.academic_repository.has_matriculation_in_program(
                            document=document,
                            document_type=document_type,
                            snies_program_code=snies_program_code,
                        )
                    )

                    # Si existe matrícula en el mismo programa,
                    # no se genera inconsistencia.
                    if has_matriculation:
                        continue

                    issues.append(
                        QualityIssue(
                            rule_id=self.rule_id,
                            rule_name=self.rule_name,
                            severity="ERROR",
                            message=(
                                "El graduado no tiene registros de "
                                "matrícula en el mismo programa académico."
                            ),
                            filename=record.filename,
                            template_name=record.template_name,
                            sheet_name=record.sheet_name,
                            row_number=record.row_number,
                            fields=[
                                "ID_TIPO_DOCUMENTO",
                                "NUM_DOCUMENTO",
                                "PRO_CONSECUTIVO",
                            ],
                            values={
                                "ID_TIPO_DOCUMENTO": document_type,
                                "NUM_DOCUMENTO": document,
                                "PRO_CONSECUTIVO": snies_program_code,
                            },
                        )
                    )

        return issues
