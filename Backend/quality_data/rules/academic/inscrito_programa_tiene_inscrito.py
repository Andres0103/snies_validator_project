from quality_data.context.load_context import LoadContext
from quality_data.rules.base_rule import BaseRule
from quality_data.schemas.quality_issue import QualityIssue

from quality_data.repositories.academic_repository import AcademicRepository

from quality_data.rules.academic.academic_record_utils import (
    normalize_text,
    normalize_document,
    normalize_numeric_code,
    build_oracle_period,
    get_value,
)

TEMPLATE_INSCRITO_PROGRAMA = "INSCRITO_PROGRAMA"


class InscritoProgramaTieneInscritoRule(BaseRule):
    """
    Comprueba que cada registro de INSCRITO_PROGRAMA
    exista en la vista de inscritos de Oracle para el
    mismo periodo académico y programa.
    """

    rule_id = "RI_011"
    rule_name = "Inscrito programa no se encuentra reportado como inscrito"

    description = (
        "Verifica que cada persona registrada en INSCRITO_PROGRAMA "
        "exista en la vista de inscritos de Oracle para el mismo "
        "periodo académico y programa."
    )

    def __init__(self, academic_repository: AcademicRepository):
        self.academic_repository = academic_repository

    def validate(self, context: LoadContext) -> list[QualityIssue]:

        issues: list[QualityIssue] = []

        inscrito_programa_sheets = context.records_by_template.get(
            TEMPLATE_INSCRITO_PROGRAMA,
            {},
        )

        programa_records = inscrito_programa_sheets.get(
            "INSCRITO_PROGRAMA",
            [],
        )

        if not programa_records:
            return issues

        for record in programa_records:

            document_type = normalize_text(get_value(record, "ID_TIPO_DOCUMENTO"))

            document = normalize_document(get_value(record, "NUM_DOCUMENTO"))

            snies_program_code = normalize_numeric_code(
                get_value(record, "PRO_CONSECUTIVO")
            )

            period = build_oracle_period(
                get_value(record, "AÑO"),
                get_value(record, "SEMESTRE"),
            )

            if not all(
                [
                    document_type,
                    document,
                    snies_program_code,
                    period,
                ]
            ):
                continue

            exists_in_oracle = self.academic_repository.has_inscrito(
                document=document,
                document_type=document_type,
                snies_program_code=snies_program_code,
                period=period,
            )

            if exists_in_oracle:
                continue

            issues.append(
                QualityIssue(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    severity="ERROR",
                    message=(
                        "La persona registrada en INSCRITO_PROGRAMA "
                        "no aparece en la vista de inscritos de Oracle "
                        "para el mismo periodo y programa."
                    ),
                    filename=record.filename,
                    template_name=record.template_name,
                    sheet_name=record.sheet_name,
                    row_number=record.row_number,
                    fields=[
                        "AÑO",
                        "SEMESTRE",
                        "ID_TIPO_DOCUMENTO",
                        "NUM_DOCUMENTO",
                        "PRO_CONSECUTIVO",
                    ],
                    values={
                        "AÑO": get_value(record, "AÑO"),
                        "SEMESTRE": get_value(record, "SEMESTRE"),
                        "ID_TIPO_DOCUMENTO": document_type,
                        "NUM_DOCUMENTO": document,
                        "PRO_CONSECUTIVO": snies_program_code,
                        "PERIODO_ORACLE": period,
                    },
                )
            )

        return issues
