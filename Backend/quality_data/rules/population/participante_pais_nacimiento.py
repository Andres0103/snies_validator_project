
from typing import Any

from quality_data.context.load_context import LoadContext
from quality_data.rules.base_rule import BaseRule
from quality_data.schemas.quality_issue import QualityIssue


TEMPLATE_PARTICIPANTE = "PARTICIPANTE"
SHEET_PARTICIPANTE = "PARTICIPANTE"


def normalize_field(value: Any) -> str:
    """Normaliza encabezados para evitar diferencias de espacios y mayúsculas."""
    if value is None:
        return ""

    return str(value).strip().upper()


def get_value(record, field: str) -> Any:
    """Obtiene el valor de una columna del registro."""
    normalized_field = normalize_field(field)

    for key, value in record.values.items():
        if normalize_field(key) == normalized_field:
            return value

    return None


def is_zero(value: Any) -> bool:
    """
    Comprueba si el valor corresponde exactamente a cero.
    Admite valores numéricos y texto '0'.
    """
    if value is None or isinstance(value, bool):
        return False

    if isinstance(value, str):
        value = value.strip()

        if not value:
            return False

    try:
        return float(value) == 0
    except (ValueError, TypeError):
        return False


class ParticipantePaisNacimientoCeroRule(BaseRule):
    """
    RPA_001:
    Identifica participantes cuyo país de nacimiento
    está registrado con el valor cero.
    """

    rule_id = "RPA_001"
    rule_name = "Participante con país de nacimiento igual a 0"

    description = (
        "Identifica participantes que tienen registrado "
        "el país de nacimiento con valor cero."
    )

    def validate(self, context: LoadContext) -> list[QualityIssue]:

        issues: list[QualityIssue] = []

        participant_sheets = context.records_by_template.get(
            TEMPLATE_PARTICIPANTE,
            {},
        )

        participant_records = participant_sheets.get(
            SHEET_PARTICIPANTE,
            [],
        )

        for record in participant_records:

            country = get_value(record, "ID_PAIS")

            if not is_zero(country):
                continue

            issues.append(
                QualityIssue(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    severity="ERROR",
                    message=(
                        "El participante tiene registrado el país "
                        "de nacimiento con valor cero (0)."
                    ),
                    filename=record.filename,
                    template_name=record.template_name,
                    sheet_name=record.sheet_name,
                    row_number=record.row_number,
                    fields=[
                        "ID_TIPO_DOCUMENTO",
                        "NUM_DOCUMENTO",
                        "ID_PAIS",
                    ],
                    values={
                        "ID_TIPO_DOCUMENTO": get_value(
                            record, "ID_TIPO_DOCUMENTO"
                        ),
                        "NUM_DOCUMENTO": get_value(
                            record, "NUM_DOCUMENTO"
                        ),
                        "ID_PAIS": country,
                    },
                )
            )

        return issues

class ParticipantePaisNacimientoVacioRule(BaseRule):
    """
    RPA_002:
    Identifica participantes cuyo país de nacimiento
    no tiene registro.
    """

    rule_id = "RPA_002"
    rule_name = "Participante con país de nacimiento vacío"

    description = (
        "Identifica participantes que no tienen registrado "
        "el país de nacimiento."
    )

    def validate(self, context: LoadContext) -> list[QualityIssue]:

        issues: list[QualityIssue] = []

        participant_sheets = context.records_by_template.get(
            TEMPLATE_PARTICIPANTE,
            {},
        )

        participant_records = participant_sheets.get(
            SHEET_PARTICIPANTE,
            [],
        )

        for record in participant_records:

            country = get_value(record, "ID_PAIS")

            # Una celda vacía de Excel puede llegar como None
            # o como una cadena vacía.
            if country is not None and not (
                isinstance(country, str) and not country.strip()
            ):
                continue

            issues.append(
                QualityIssue(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    severity="ERROR",
                    message=(
                        "El participante no tiene registrado "
                        "el país de nacimiento."
                    ),
                    filename=record.filename,
                    template_name=record.template_name,
                    sheet_name=record.sheet_name,
                    row_number=record.row_number,
                    fields=[
                        "ID_TIPO_DOCUMENTO",
                        "NUM_DOCUMENTO",
                        "ID_PAIS",
                    ],
                    values={
                        "ID_TIPO_DOCUMENTO": get_value(
                            record, "ID_TIPO_DOCUMENTO"
                        ),
                        "NUM_DOCUMENTO": get_value(
                            record, "NUM_DOCUMENTO"
                        ),
                        "ID_PAIS": country,
                    },
                )
            )

        return issues


class ParticipanteEmailInstitucionalRule(BaseRule):
    """
    RPA_003:
    Identifica participantes cuyo email institucional
    no tiene una estructura válida.
    """

    rule_id = "RPA_003"
    rule_name = (
        "Email institucional del participante "
        "no está debidamente estructurado"
    )

    description = (
        "El email institucional debe tener un nombre de usuario "
        "y un dominio separados por el símbolo @."
    )

    def validate(self, context: LoadContext) -> list[QualityIssue]:

        issues: list[QualityIssue] = []

        participant_sheets = context.records_by_template.get(
            TEMPLATE_PARTICIPANTE,
            {},
        )

        participant_records = participant_sheets.get(
            SHEET_PARTICIPANTE,
            [],
        )

        for record in participant_records:

            email = get_value(record, "EMAIL_INSTITUCIONAL")

            if is_valid_email_structure(email):
                continue

            issues.append(
                QualityIssue(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    severity="ERROR",
                    message=(
                        "El email institucional del participante "
                        "no tiene una estructura válida."
                    ),
                    filename=record.filename,
                    template_name=record.template_name,
                    sheet_name=record.sheet_name,
                    row_number=record.row_number,
                    fields=[
                        "ID_TIPO_DOCUMENTO",
                        "NUM_DOCUMENTO",
                        "EMAIL_INSTITUCIONAL",
                    ],
                    values={
                        "ID_TIPO_DOCUMENTO": get_value(
                            record, "ID_TIPO_DOCUMENTO"
                        ),
                        "NUM_DOCUMENTO": get_value(
                            record, "NUM_DOCUMENTO"
                        ),
                        "EMAIL_INSTITUCIONAL": email,
                    },
                )
            )

        return issues

class ParticipanteMunicipioNacimientoVacioRule(BaseRule):
    """
    RPA_004:
    Identifica participantes cuyo municipio de nacimiento
    no tiene registro.
    """

    rule_id = "RPA_004"
    rule_name = "Participante con municipio nacimiento vacío"

    description = (
        "Identifica participantes que no tienen registrado "
        "el municipio de nacimiento."
    )

    def validate(self, context: LoadContext) -> list[QualityIssue]:

        issues: list[QualityIssue] = []

        participant_sheets = context.records_by_template.get(
            TEMPLATE_PARTICIPANTE,
            {},
        )

        participant_records = participant_sheets.get(
            SHEET_PARTICIPANTE,
            [],
        )

        for record in participant_records:

            municipality = get_value(record, "ID_MUNICIPIO")

            # RPA_004 identifica únicamente el municipio nulo o vacío.
            if municipality is not None and not (
                isinstance(municipality, str)
                and not municipality.strip()
            ):
                continue

            issues.append(
                QualityIssue(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    severity="ERROR",
                    message=(
                        "El participante no tiene registrado "
                        "el municipio de nacimiento."
                    ),
                    filename=record.filename,
                    template_name=record.template_name,
                    sheet_name=record.sheet_name,
                    row_number=record.row_number,
                    fields=[
                        "ID_TIPO_DOCUMENTO",
                        "NUM_DOCUMENTO",
                        "ID_MUNICIPIO",
                    ],
                    values={
                        "ID_TIPO_DOCUMENTO": get_value(
                            record, "ID_TIPO_DOCUMENTO"
                        ),
                        "NUM_DOCUMENTO": get_value(
                            record, "NUM_DOCUMENTO"
                        ),
                        "ID_MUNICIPIO": municipality,
                    },
                )
            )

        return issues

def is_valid_email_structure(value: Any) -> bool:
    """
    Verifica que el correo tenga usuario y dominio
    separados por un único símbolo @.

    Los valores vacíos no se reportan con esta regla.
    """
    if value is None:
        return True

    email = str(value).strip()

    if not email:
        return True

    if any(character.isspace() for character in email):
        return False

    if email.count("@") != 1:
        return False

    username, domain = email.split("@")

    return bool(username and domain)
class ParticipanteEmailPersonalRule(BaseRule):
    """
    RPA_005:
    Identifica participantes cuyo email personal
    no tiene una estructura válida.
    """

    rule_id = "RPA_005"
    rule_name = "Email personal del participante no está debidamente estructurado"

    description = (
        "El email personal debe tener un nombre de usuario "
        "y un dominio separados por el símbolo @."
    )

    def validate(self, context: LoadContext) -> list[QualityIssue]:
        issues: list[QualityIssue] = []

        participant_sheets = context.records_by_template.get(
            TEMPLATE_PARTICIPANTE, {}
        )
        participant_records = participant_sheets.get(
            SHEET_PARTICIPANTE, []
        )

        for record in participant_records:
            email = get_value(record, "EMAIL_PERSONAL")

            if is_valid_email_structure(email):
                continue

            issues.append(
                QualityIssue(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    severity="ERROR",
                    message=(
                        "El email personal del participante "
                        "no tiene una estructura válida."
                    ),
                    filename=record.filename,
                    template_name=record.template_name,
                    sheet_name=record.sheet_name,
                    row_number=record.row_number,
                    fields=[
                        "ID_TIPO_DOCUMENTO",
                        "NUM_DOCUMENTO",
                        "EMAIL_PERSONAL",
                    ],
                    values={
                        "ID_TIPO_DOCUMENTO": get_value(
                            record, "ID_TIPO_DOCUMENTO"
                        ),
                        "NUM_DOCUMENTO": get_value(
                            record, "NUM_DOCUMENTO"
                        ),
                        "EMAIL_PERSONAL": email,
                    },
                )
            )

        return issues

VALID_DOCUMENT_TYPES = {
    "CC",
    "DE",
    "CE",
    "TI",
    "PS",
    "CA",
    "PT",
}


def is_valid_document_type(value: Any) -> bool:
    """
    Comprueba si el tipo de documento pertenece
    al conjunto de valores permitidos por MEN.
    """
    if value is None:
        return False

    document_type = str(value).strip()

    if not document_type:
        return False

    return document_type in VALID_DOCUMENT_TYPES

class ParticipanteTipoDocumentoInvalidoRule(BaseRule):
    """
    RPA_006:
    Identifica participantes cuyo tipo de documento
    no corresponde a uno de los valores permitidos.
    """

    rule_id = "RPA_006"
    rule_name = "Participante con tipo de documento inválido"

    description = (
        "El tipo de documento debe corresponder a uno de los "
        "valores permitidos por MEN: CC, DE, CE, TI, PS, CA o PT."
    )

    def validate(self, context: LoadContext) -> list[QualityIssue]:
        issues: list[QualityIssue] = []

        participant_sheets = context.records_by_template.get(
            TEMPLATE_PARTICIPANTE, {}
        )
        participant_records = participant_sheets.get(
            SHEET_PARTICIPANTE, []
        )

        for record in participant_records:
            document_type = get_value(
                record, "ID_TIPO_DOCUMENTO"
            )

            # La obligatoriedad se gestiona en el motor principal.
            # Esta regla se concentra en los valores diligenciados.
            if document_type is None:
                continue

            if isinstance(document_type, str) and not document_type.strip():
                continue

            if is_valid_document_type(document_type):
                continue

            issues.append(
                QualityIssue(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    severity="ERROR",
                    message=(
                        "El tipo de documento del participante "
                        "no corresponde a un valor permitido por MEN."
                    ),
                    filename=record.filename,
                    template_name=record.template_name,
                    sheet_name=record.sheet_name,
                    row_number=record.row_number,
                    fields=[
                        "ID_TIPO_DOCUMENTO",
                        "NUM_DOCUMENTO",
                    ],
                    values={
                        "ID_TIPO_DOCUMENTO": document_type,
                        "NUM_DOCUMENTO": get_value(
                            record, "NUM_DOCUMENTO"
                        ),
                    },
                )
            )

        return issues