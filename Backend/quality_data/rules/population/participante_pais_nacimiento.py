from typing import Any
import re
from datetime import datetime


from quality_data.context.load_context import LoadContext
from quality_data.rules.base_rule import BaseRule
from quality_data.schemas.quality_issue import QualityIssue

from datetime import date, datetime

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
                        "ID_TIPO_DOCUMENTO": get_value(record, "ID_TIPO_DOCUMENTO"),
                        "NUM_DOCUMENTO": get_value(record, "NUM_DOCUMENTO"),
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
        "Identifica participantes que no tienen registrado " "el país de nacimiento."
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
                        "El participante no tiene registrado " "el país de nacimiento."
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
                        "ID_TIPO_DOCUMENTO": get_value(record, "ID_TIPO_DOCUMENTO"),
                        "NUM_DOCUMENTO": get_value(record, "NUM_DOCUMENTO"),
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
        "Email institucional del participante " "no está debidamente estructurado"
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
                        "ID_TIPO_DOCUMENTO": get_value(record, "ID_TIPO_DOCUMENTO"),
                        "NUM_DOCUMENTO": get_value(record, "NUM_DOCUMENTO"),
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
                isinstance(municipality, str) and not municipality.strip()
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
                        "ID_TIPO_DOCUMENTO": get_value(record, "ID_TIPO_DOCUMENTO"),
                        "NUM_DOCUMENTO": get_value(record, "NUM_DOCUMENTO"),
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

        participant_sheets = context.records_by_template.get(TEMPLATE_PARTICIPANTE, {})
        participant_records = participant_sheets.get(SHEET_PARTICIPANTE, [])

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
                        "ID_TIPO_DOCUMENTO": get_value(record, "ID_TIPO_DOCUMENTO"),
                        "NUM_DOCUMENTO": get_value(record, "NUM_DOCUMENTO"),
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

        participant_sheets = context.records_by_template.get(TEMPLATE_PARTICIPANTE, {})
        participant_records = participant_sheets.get(SHEET_PARTICIPANTE, [])

        for record in participant_records:
            document_type = get_value(record, "ID_TIPO_DOCUMENTO")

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
                        "NUM_DOCUMENTO": get_value(record, "NUM_DOCUMENTO"),
                    },
                )
            )

        return issues


class ParticipanteNumeroDocumentoNoNumericoRule(BaseRule):
    """
    RPA_007:
    Identifica participantes cuyo número de documento
    contiene caracteres no numéricos cuando el tipo
    de documento es CC o TI.
    """

    rule_id = "RPA_007"
    rule_name = "Número de documento del participante debe ser numérico"

    description = (
        "Identifica participantes con tipo de documento CC o TI "
        "cuyo número de documento contiene caracteres no numéricos."
    )

    @staticmethod
    def is_numeric_document(value: Any) -> bool:
        """
        Comprueba que el documento contenga únicamente dígitos.

        Admite números enteros y valores numéricos enteros
        que Excel haya entregado como float (ejemplo: 12345.0).

        No admite espacios, letras ni caracteres especiales.
        """
        if value is None or isinstance(value, bool):
            return False

        if isinstance(value, int):
            return True

        if isinstance(value, float):
            return value.is_integer() and value >= 0

        document = str(value)

        return bool(document) and document.isdigit()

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
            document_type = get_value(
                record,
                "ID_TIPO_DOCUMENTO",
            )

            # Esta regla solamente aplica a CC y TI.
            if document_type not in {"CC", "TI"}:
                continue

            document_number = get_value(
                record,
                "NUM_DOCUMENTO",
            )

            # Los valores vacíos corresponden a la validación
            # de obligatoriedad de la plantilla.
            if document_number is None:
                continue

            if isinstance(document_number, str) and not document_number:
                continue

            if self.is_numeric_document(document_number):
                continue

            issues.append(
                QualityIssue(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    severity="ERROR",
                    message=(
                        "El número de documento del participante "
                        "debe contener únicamente números cuando "
                        "el tipo de documento es CC o TI."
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
                        "NUM_DOCUMENTO": document_number,
                    },
                )
            )

        return issues

class ParticipanteDocumentoNoCoincideFechaNacimientoRule(BaseRule):
    """
    RPA_013:
    Identifica participantes con TI cuyo número de documento
    no corresponde a su fecha de nacimiento.

    Los primeros seis dígitos del documento representan
    la fecha de nacimiento en formato AAMMDD.
    """

    rule_id = "RPA_013"
    rule_name = (
        "Participante con número de documento no corresponde "
        "a la fecha de nacimiento"
    )

    description = (
        "Los seis primeros dígitos del número de documento "
        "deben coincidir con la fecha de nacimiento registrada."
    )

    @staticmethod
    def normalize_document_number(value: Any) -> str:
        if value is None or isinstance(value, bool):
            return ""

        if isinstance(value, int):
            return str(value)

        if isinstance(value, float):
            if not value.is_integer():
                return ""
            return str(int(value))

        return str(value).strip()

    @staticmethod
    def parse_birth_date(value: Any) -> date | None:
        """
        Convierte la fecha de nacimiento a date.

        Admite objetos date/datetime y los formatos definidos
        en rules.yaml para PARTICIPANTE.
        """
        if value is None:
            return None

        if isinstance(value, datetime):
            return value.date()

        if isinstance(value, date):
            return value

        if isinstance(value, str):
            value = value.strip()

            if not value:
                return None

            formats = (
                "%d/%m/%Y",
                "%d-%m-%Y",
                "%Y-%m-%d",
            )

            for date_format in formats:
                try:
                    return datetime.strptime(
                        value,
                        date_format,
                    ).date()
                except ValueError:
                    continue

        return None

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
            document_type = get_value(
                record,
                "ID_TIPO_DOCUMENTO",
            )

            # RPA_013 aplica exclusivamente a TI.
            if str(document_type).strip().upper() != "TI":
                continue

            document_number = self.normalize_document_number(
                get_value(record, "NUM_DOCUMENTO")
            )

            # Solo se evalúan documentos de 11 dígitos.
            if len(document_number) != 11:
                continue

            # Los documentos no numéricos corresponden a RPA_007.
            if not document_number.isdigit():
                continue

            birth_date_value = get_value(
                record,
                "FECHA_NACIMIENTO",
            )

            birth_date = self.parse_birth_date(
                birth_date_value
            )

            # La obligatoriedad y el formato de la fecha
            # se validan en templates.
            if birth_date is None:
                continue

            document_birth_date = document_number[:6]

            expected_birth_date = birth_date.strftime("%y%m%d")

            if document_birth_date == expected_birth_date:
                continue

            issues.append(
                QualityIssue(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    severity="ERROR",
                    message=(
                        "Los primeros seis dígitos de la tarjeta "
                        "de identidad no corresponden a la fecha "
                        "de nacimiento registrada para el participante."
                    ),
                    filename=record.filename,
                    template_name=record.template_name,
                    sheet_name=record.sheet_name,
                    row_number=record.row_number,
                    fields=[
                        "ID_TIPO_DOCUMENTO",
                        "NUM_DOCUMENTO",
                        "FECHA_NACIMIENTO",
                    ],
                    values={
                        "ID_TIPO_DOCUMENTO": document_type,
                        "NUM_DOCUMENTO": get_value(
                            record,
                            "NUM_DOCUMENTO",
                        ),
                        "FECHA_NACIMIENTO": birth_date_value,
                    },
                )
            )

        return issues

class ParticipanteNumeroDocumentoCaracteresInvalidosRule(BaseRule):
    """
    RPA_015:
    Identifica participantes cuyo número de documento contiene
    letras, espacios o caracteres especiales.

    CC y TI se excluyen porque estos tipos ya son evaluados
    por RPA_007.
    """

    rule_id = "RPA_015"
    rule_name = (
        "Número de documento del participante tiene caracteres inválidos"
    )

    description = (
        "Identifica números de documento que contienen letras, "
        "espacios o caracteres especiales."
    )

    @staticmethod
    def normalize_document_number(value: Any) -> str:
        """
        Normaliza valores numéricos provenientes de Excel.
        """
        if value is None or isinstance(value, bool):
            return ""

        if isinstance(value, int):
            return str(value)

        if isinstance(value, float):
            if not value.is_integer():
                return str(value)
            return str(int(value))

        return str(value).strip()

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
            document_type = get_value(
                record,
                "ID_TIPO_DOCUMENTO",
            )

            normalized_type = (
                str(document_type).strip().upper()
                if document_type is not None
                else ""
            )

            # CC y TI ya están cubiertos por RPA_007.
            if normalized_type in {"CC", "TI"}:
                continue

            document_number = get_value(
                record,
                "NUM_DOCUMENTO",
            )

            # Los valores vacíos corresponden a las validaciones
            # de obligatoriedad de la plantilla.
            if document_number is None:
                continue

            normalized_number = self.normalize_document_number(
                document_number
            )

            if not normalized_number:
                continue

            # Solo se permiten dígitos ASCII del 0 al 9.
            if re.fullmatch(r"[0-9]+", normalized_number):
                continue

            issues.append(
                QualityIssue(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    severity="ERROR",
                    message=(
                        "El número de documento contiene letras, "
                        "espacios o caracteres especiales."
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
                        "NUM_DOCUMENTO": document_number,
                    },
                )
            )

        return issues

class ParticipanteTarjetaIdentidadFechaInvalidaRule(BaseRule):
    """
    RPA_025:
    Identifica tarjetas de identidad cuyos primeros seis
    caracteres no representan una fecha válida en formato AAMMDD.
    """

    rule_id = "RPA_025"

    rule_name = (
        "Participante con número de Tarjeta de Identidad incorrecto. "
        "Los 6 primeros caracteres no son de una fecha de nacimiento válida"
    )

    description = (
        "Identifica participantes con tipo de documento TI cuyos "
        "primeros seis caracteres no corresponden a una fecha válida "
        "en formato AAMMDD."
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

            document_type = get_value(
                record,
                "ID_TIPO_DOCUMENTO",
            )

            document_number = get_value(
                record,
                "NUM_DOCUMENTO",
            )

            # Esta regla aplica exclusivamente a TI.
            if normalize_field(document_type) != "TI":
                continue

            if document_number is None:
                continue

            normalized_number = str(document_number).strip()

            # La longitud total se valida en otra regla.
            # Aquí necesitamos al menos seis caracteres.
            if len(normalized_number) < 6:
                continue

            date_part = normalized_number[:6]

            # Los caracteres no numéricos corresponden
            # a otra validación.
            if not date_part.isascii() or not date_part.isdigit():
                continue

            try:
                datetime.strptime(date_part, "%y%m%d")
                continue
            except ValueError:
                pass

            issues.append(
                QualityIssue(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    severity="ERROR",
                    message=(
                        "Los primeros seis caracteres del número "
                        "de tarjeta de identidad no representan una "
                        "fecha válida en formato AAMMDD."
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
                        "NUM_DOCUMENTO": document_number,
                    },
                )
            )

        return issues