"""
Validador de celdas y reglas de negocio.

Este módulo contiene las funciones encargadas de validar valores
individuales utilizando las reglas definidas en ValidationRule.

No debe contener condiciones particulares de una plantilla.
Las restricciones específicas se reciben mediante la configuración.
"""

from __future__ import annotations

# ============================================================
# 1. IMPORTACIONES
# ============================================================

from cmath import isfinite
import datetime
import unicodedata
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any

from rules.general_model import DataType, ValidationRule

from validators.blank_utils import is_blank

import re

# ============================================================
# 2. ESTRUCTURA PARA REPORTAR ERRORES
# ============================================================


@dataclass
class Issue:
    """Representa un problema encontrado durante una validación."""

    message: str
    severity: str = "error"


# ============================================================
# 3. FUNCIONES AUXILIARES
# ============================================================


def _is_alphabetic_text(value: str) -> bool:
    if not isinstance(value, str) or not value:
        return False

    allowed_punctuation = {" ", "-", "'", "’", "`"}

    for char in value:
        category = unicodedata.category(char)

        if category.startswith("L") or category.startswith("M"):
            continue

        if char in allowed_punctuation:
            continue

        return False

    return True


def _is_descriptive_alphanumeric(value: str) -> bool:
    """
    Comprueba que el texto contenga letras, números,
    espacios y signos de puntuación.
    """

    for char in value:
        category = unicodedata.category(char)

        if category.startswith(("L", "M", "N", "P")):
            continue

        if char.isspace():
            continue

        return False

    return True


def _to_number(value: Any) -> Decimal | None:
    """
    Convierte un valor a Decimal sin introducir imprecisiones
    propias de la conversión a float.
    """

    # evitamos convertir valores booleanos a números poruqe un bool no debe considerarse un número en este contexto
    if isinstance(value, bool):
        return None

    # validamos que el valor sea finito
    if isinstance(value, Decimal):
        if value.is_finite():
            return value
        return None

    # convertimos a Decimal desde int o float, evitando problemas de precisión
    if isinstance(value, (int, float)):
        try:
            num = Decimal(str(value))
            if num.is_finite():
                return num

            return None
        except InvalidOperation:
            return None

    if isinstance(value, str):
        try:
            num = Decimal(value.strip())
            if num.is_finite():
                return num
            return None

        except InvalidOperation:
            return None

    return None


def _to_date(value: Any, formats: list[str]) -> datetime.date | None:

    # 1. Comprobar si está vacío.
    if is_blank(value):
        return None

    # 2. Si es datetime, obtener únicamente la fecha.
    if isinstance(value, datetime.datetime):
        return value.date()

    # 3. Si ya es date, devolverlo directamente.
    if isinstance(value, datetime.date):
        return value

    # 4. Si no es string, retornar None.
    if not isinstance(value, str):
        return None

    # 5. Definir los formatos predeterminados.
    if not formats:
        formats = ["%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"]

    # 6. Intentar convertir utilizando cada formato.
    for formato in formats:
        try:
            fecha = datetime.datetime.strptime(value.strip(), formato)

            # Retornar únicamente la fecha.
            return fecha.date()

        except ValueError:
            # Intentar con el siguiente formato.
            continue

    # 7. Ningún formato consiguió convertir el valor.
    return None


# ============================================================
# 4. VALIDACIÓN GENERAL DE CELDAS
# ============================================================


def validate_cell(
    rule: ValidationRule,
    value: Any,
    conditional_applies: bool | None = None,
) -> list[Issue]:
    """
    Valida una celda utilizando las propiedades de ValidationRule.
    """

    issues: list[Issue] = []

    # --------------------------------------------------------
    # 4.1. Validación de obligatoriedad
    # --------------------------------------------------------

    if is_blank(value):

        if rule.required:
            issues.append(Issue(f"Campo obligatorio vacío ('{rule.column_name}')."))

        elif conditional_applies is True:
            if rule.conditional_requirement:
                condition_description = rule.conditional_requirement.raw_text
            else:
                condition_description = "se cumple la condición definida para el campo"

            issues.append(
                Issue(
                    f"Campo obligatorio por condición: " f"{condition_description}.",
                    severity="error",
                )
            )

        elif rule.conditional_requirement and conditional_applies is None:
            issues.append(
                Issue(
                    f"Campo vacío; verificar si aplica: "
                    f"{rule.conditional_requirement.raw_text}.",
                    severity="warning",
                )
            )

        # Si está vacío, no se ejecutan las demás validaciones.
        return issues

    # --------------------------------------------------------
    # 4.2. Preparación del valor
    # --------------------------------------------------------

    text_value = str(value).strip()

    # --------------------------------------------------------
    # 4.2.1. Validación de valores expresamente excluidos
    # --------------------------------------------------------

    is_excluded = False

    if rule.excluded_values:

        is_excluded = text_value in rule.excluded_values

        # Comparar representaciones numéricas equivalentes.
        # Ejemplo: 170, 170.0 y "170.0".
        if not is_excluded and not isinstance(value, bool):

            numeric_value = _to_number(value)

            if numeric_value is not None:

                for excluded_value in rule.excluded_values:

                    numeric_excluded = _to_number(excluded_value)

                    if (
                        numeric_excluded is not None
                        and numeric_value == numeric_excluded
                    ):
                        is_excluded = True
                        break

        if is_excluded:
            issues.append(
                Issue(
                    f"El valor '{text_value}' no está permitido "
                    f"para el campo '{rule.column_name}'."
                )
            )

    # --------------------------------------------------------
    # 4.2.2. Cálculo de longitud
    # --------------------------------------------------------

    length_value = len(text_value)

    if rule.datatype == DataType.INTEGER:
        numeric_value = _to_number(value)

        if (
            numeric_value is not None
            and numeric_value == numeric_value.to_integral_value()
        ):
            length_value = len(str(abs(int(numeric_value))))

    # --------------------------------------------------------
    # 4.3. Validación del tipo de dato
    # --------------------------------------------------------

    if rule.datatype == DataType.ALPHANUMERIC:
        pass

    elif rule.datatype == DataType.ALPHABETIC:

        if not _is_alphabetic_text(text_value):
            issues.append(Issue("El campo debe contener únicamente letras."))

    elif rule.datatype == DataType.INTEGER:

        num = _to_number(value)

        if num is None or num != num.to_integral_value():
            issues.append(Issue("El campo debe contener un número entero válido."))

    elif rule.datatype == DataType.DECIMAL:

        if _to_number(value) is None:
            issues.append(Issue("El campo debe contener un valor numérico válido."))

    elif rule.datatype == DataType.DATE:

        if _to_date(value, rule.date_formats) is None:
            fmt = rule.date_formats[0] if rule.date_formats else "DD-MM-AAAA"

            issues.append(
                Issue(
                    f"El campo debe contener una fecha válida "
                    f"(formato esperado {fmt})."
                )
            )

    # --------------------------------------------------------
    # 4.4. Validación de longitud máxima
    # --------------------------------------------------------

    if rule.max_length is not None and length_value > rule.max_length:
        message = (
            f"El campo '{rule.column_name}' supera la longitud máxima "
            f"permitida de {rule.max_length} caracteres.\n\n"
            f"Verifique que esté ingresando el código correspondiente y no "
            f"el nombre o la descripción del elemento."
        )

        if rule.description:
            message += f" {rule.description}"

        if rule.allowed_values:
            allowed_codes = ", ".join(
                str(item.code).strip() for item in rule.allowed_values
            )
            message += f"\nLos códigos posibles son: {allowed_codes}."

        issues.append(Issue(message))

    # --------------------------------------------------------
    # 4.5. Validación de longitud mínima
    # --------------------------------------------------------

    if rule.min_length is not None and length_value < rule.min_length:
        issues.append(
            Issue(
                f"La longitud es de {length_value} caracteres; "
                f"mínimo permitido: {rule.min_length}."
            )
        )

    # --------------------------------------------------------
    # 4.6. Validación de longitud exacta
    # --------------------------------------------------------

    if rule.exact_length is not None and length_value != rule.exact_length:
        issues.append(
            Issue(
                f"La longitud debe ser exactamente " f"{rule.exact_length} caracteres."
            )
        )

    # --------------------------------------------------------
    # 4.7. Validación de valores permitidos
    # --------------------------------------------------------

    if rule.allowed_values:

        value_text = str(value).strip()

        allowed_codes = {str(item.code).strip() for item in rule.allowed_values}

        allowed_displays = {str(item.display).strip() for item in rule.allowed_values}

        is_valid = value_text in allowed_codes or value_text in allowed_displays

        if not is_valid and rule.datatype in {
            DataType.INTEGER,
            DataType.DECIMAL,
        }:

            if not isinstance(value, bool):

                allowed_numeric_codes = set()
                numeric_value = _to_number(value)

                for code in allowed_codes:
                    numeric_code = _to_number(code)

                    if numeric_code is not None:
                        allowed_numeric_codes.add(numeric_code)

                is_valid = (
                    numeric_value is not None and numeric_value in allowed_numeric_codes
                )

        if not is_valid:
            # Mostrar los códigos configurados para facilitar la corrección.
            allowed_values_text = ", ".join(sorted(allowed_codes))

            if rule.column_name == "ID_TIPO_DOCUMENTO":
                document_type_descriptions = {
                    "CC": "Cédula de ciudadanía",
                    "DE": "Documento de Identidad Extranjera",
                    "CE": "Cédula de Extranjería",
                    "TI": "Tarjeta de Identidad",
                    "PS": "Pasaporte",
                    "CA": "Certificado cabildo",
                    "PT": "Permiso por Protección Temporal",
                }
                allowed_values_text = "; ".join(
                    f"{code} ({document_type_descriptions[code]})"
                    if code in document_type_descriptions
                    else code
                    for code in sorted(allowed_codes)
                )

            issues.append(
                Issue(
                    f"El valor '{value_text}' no es válido para la columna "
                    f"'{rule.column_name}'. Valores permitidos: "
                    f"{allowed_values_text}."
                )
            )

    return issues


# ============================================================
# 5. VALIDACIÓN DE REGLAS DE NEGOCIO INDIVIDUALES
# ============================================================


def validate_business_rule(
    kind: str,
    params: dict,
    value: Any,
    row_values: dict[str, Any],
) -> list[Issue]:
    """
    Ejecuta reglas de negocio que requieren evaluar un valor
    junto con otros datos de la misma fila.
    """

    issues: list[Issue] = []

    # --------------------------------------------------------
    # 5.1. Comprobación de valores vacíos
    # --------------------------------------------------------

    if is_blank(value):
        return issues

    # --------------------------------------------------------
    # 5.2. Fecha dentro de un rango de años anteriores
    # --------------------------------------------------------

    if kind == "date_within_past_years":

        date_value = _to_date(value, [])

        if date_value:
            years = params.get("years", 80)
            today = datetime.date.today()

            try:
                earliest = today.replace(year=today.year - years)
            except ValueError:
                # Maneja el caso del 29 de febrero
                # cuando el año de destino no es bisiesto.
                earliest = today.replace(
                    year=today.year - years,
                    day=28,
                )

            if not (earliest <= date_value <= today):
                issues.append(
                    Issue(
                        params.get(
                            "message",
                            "Fecha fuera de rango.",
                        )
                    )
                )

    # --------------------------------------------------------
    # 5.3. Comparación entre dos fechas
    # --------------------------------------------------------

    elif kind == "date_after_column":

        date_value = _to_date(value, [])
        after_column = params.get("after_column")
        other_value = row_values.get(after_column)

        other_date = _to_date(other_value, []) if other_value is not None else None

        if date_value and other_date:

            strict = params.get("strict", False)

            if strict:
                valid = date_value > other_date
            else:
                valid = date_value >= other_date

            if not valid:
                default_message = (
                    "La fecha final debe ser posterior " "a la fecha de inicio."
                    if strict
                    else "La fecha final debe ser igual o posterior "
                    "a la fecha de inicio."
                )

                issues.append(Issue(params.get("message", default_message)))

    # --------------------------------------------------------
    # 5.4. Validación de valores no negativos
    # --------------------------------------------------------

    elif kind == "non_negative":

        num = _to_number(value)

        if num is not None and num < 0:
            issues.append(
                Issue(
                    params.get(
                        "message",
                        "El valor no puede ser negativo.",
                    )
                )
            )

    # --------------------------------------------------------
    # 5.5. Validación de valor no negativo y longitud mínima
    # --------------------------------------------------------

    elif kind == "non_negative_with_min_length":

        num = _to_number(value)
        text_value = str(value).strip()
        min_length = params.get("min_length", 1)

        if num is not None and num < 0:
            issues.append(
                Issue(
                    params.get(
                        "message",
                        "El valor no puede ser negativo.",
                    )
                )
            )

        if len(text_value) < min_length:
            issues.append(
                Issue(
                    f"La longitud es menor que el mínimo permitido "
                    f"de {min_length} caracteres."
                )
            )

        # --------------------------------------------------------
    # VALIDACIÓN NUMÉRICA MENOR QUE OTRA COLUMNA
    # --------------------------------------------------------

    elif kind == "numeric_less_than_column":

        other_column = params.get("other_column")

        if not other_column:
            raise ValueError(
                "La regla numeric_less_than_column "
                "requiere la propiedad 'other_column'."
            )

        other_value = row_values.get(other_column)

        # No comparar si alguno de los valores está vacío.
        if is_blank(value) or is_blank(other_value):
            return issues

        current_number = _to_number(value)
        other_number = _to_number(other_value)

        if current_number is None or other_number is None:
            issues.append(Issue("Los dos campos deben contener valores numéricos."))

        elif current_number >= other_number:
            issues.append(
                Issue(
                    params.get(
                        "message", f"El valor debe ser menor que {other_column}."
                    )
                )
            )

    # --------------------------------------------------------
    # 5.6. Validación básica de formato de correo electrónico
    # --------------------------------------------------------

    elif kind == "email_format":

        email = str(value).strip()

        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            issues.append(
                Issue(
                    params.get(
                        "message",
                        "El correo electrónico no tiene un formato válido.",
                    )
                )
            )

        # --------------------------------------------------------
    # Validación de valores permitidos según otra columna
    # --------------------------------------------------------

    # --------------------------------------------------------
    # 5.7. Validación condicional entre campos de una misma fila
    # --------------------------------------------------------

    elif kind == "conditional_allowed_values":

        conditions = params.get("conditions", [])

        if not isinstance(conditions, list):
            raise ValueError("'conditions' debe ser una lista.")

        def normalize_code(code: Any) -> str:
            """
            Normaliza códigos para comparar correctamente
            valores como 1, 1.0 y '1'.
            """
            number = _to_number(code)

            if number is not None and number == number.to_integral_value():
                return str(int(number))

            return str(code).strip()

        for condition in conditions:

            if not isinstance(condition, dict):
                raise ValueError("Cada condición debe ser un diccionario.")

            when = condition.get("when", {})

            if not isinstance(when, dict):
                raise ValueError("'when' debe ser un diccionario.")

            column = when.get("column")
            operator = when.get("operator", "eq")

            if not column:
                raise ValueError("Cada condición debe indicar la columna que evalúa.")

            other_value = row_values.get(column)

            # Si el campo relacionado está vacío, la regla
            # no se evalúa aquí. Su obligatoriedad se valida aparte.
            if is_blank(other_value):
                continue

            normalized_other = normalize_code(other_value)

            if operator == "eq":

                if "value" not in when:
                    raise ValueError("El operador 'eq' requiere 'value'.")

                matches = normalized_other == normalize_code(when["value"])

            elif operator == "in":

                values = when.get("values")

                if not isinstance(values, list):
                    raise ValueError("El operador 'in' requiere una lista en 'values'.")

                normalized_values = {normalize_code(item) for item in values}

                matches = normalized_other in normalized_values

            else:
                raise ValueError(f"Operador no soportado: {operator}")

            if not matches:
                continue

            normalized_value = normalize_code(value)

            forbidden_values = condition.get(
                "forbidden_values",
                [],
            )

            allowed_values = condition.get("allowed_values")

            normalized_forbidden = {normalize_code(item) for item in forbidden_values}

            if normalized_value in normalized_forbidden:
                issues.append(
                    Issue(
                        condition.get(
                            "message",
                            "El valor no es coherente con el campo relacionado.",
                        )
                    )
                )

            elif allowed_values is not None:

                normalized_allowed = {normalize_code(item) for item in allowed_values}

                if normalized_value not in normalized_allowed:
                    issues.append(
                        Issue(
                            condition.get(
                                "message",
                                "El valor no es coherente con el campo relacionado.",
                            )
                        )
                    )

    elif kind == "conditional_allowed_values":

        conditions = params.get("conditions", [])

        if not isinstance(conditions, list):
            raise ValueError("'conditions' debe ser una lista.")

        for condition in conditions:

            when = condition.get("when", {})
            column = when.get("column")
            operator = when.get("operator", "eq")
            expected = when.get("value")

            if not column:
                raise ValueError("La condición debe indicar una columna.")

            other_value = row_values.get(column)

            if is_blank(other_value):
                continue

            matches = False

            if operator == "eq":
                matches = str(other_value).strip() == str(expected).strip()

            elif operator == "in":
                values = when.get("values", [])
                matches = str(other_value).strip() in {
                    str(item).strip() for item in values
                }

            else:
                raise ValueError(f"Operador no soportado: {operator}")

            if not matches:
                continue

            forbidden_values = condition.get(
                "forbidden_values",
                [],
            )

            allowed_values = condition.get(
                "allowed_values",
            )

            current_value = str(value).strip()

            if current_value in {str(item).strip() for item in forbidden_values}:
                issues.append(
                    Issue(condition.get("message", "El valor no cumple la condición."))
                )

            elif allowed_values is not None:

                allowed = {str(item).strip() for item in allowed_values}

                if current_value not in allowed:
                    issues.append(
                        Issue(
                            condition.get("message", "El valor no cumple la condición.")
                        )
                    )

    return issues
