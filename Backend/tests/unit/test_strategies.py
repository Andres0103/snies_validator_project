
import pytest

from rules.general_model import AllowedValue, ValidationRule
from rules.strategies.list_recognizer import (
    ListRecognizer,
    _dedupe,
)


# ============================================================
# FIXTURES Y UTILIDADES
# ============================================================

@pytest.fixture
def recognizer():
    return ListRecognizer()


@pytest.fixture
def rule():
    return ValidationRule(column_name="Programa")


def values_as_tuples(rule):
    return [
        (value.code, value.label)
        for value in rule.allowed_values
    ]


# ============================================================
# RECONOCIMIENTO GENERAL
# ============================================================

def test_does_not_replace_existing_allowed_values(recognizer, rule):
    rule.allowed_values = [
        AllowedValue(code="1", label="Existente")
    ]

    text = "Los valores válidos son:\n2 Nuevo\n3 Otro"

    result = recognizer.recognize(text, rule)

    assert result == text
    assert values_as_tuples(rule) == [("1", "Existente")]


def test_returns_original_text_when_no_list_is_found(recognizer, rule):
    text = "Este campo identifica el programa académico."

    result = recognizer.recognize(text, rule)

    assert result == text
    assert rule.allowed_values == []


# ============================================================
# LISTAS EXPLÍCITAS
# ============================================================

def test_recognizes_explicit_numeric_list(recognizer, rule):
    text = (
        "Los valores válidos son:\n"
        "1 Sector empresarial\n"
        "2 Sector público\n"
        "3 Sector mixto"
    )

    result = recognizer.recognize(text, rule)

    assert values_as_tuples(rule) == [
        ("1", "Sector empresarial"),
        ("2", "Sector público"),
        ("3", "Sector mixto"),
    ]
    assert result == ""


def test_preserves_text_before_and_after_explicit_list(
    recognizer, rule
):
    text = (
        "Descripción inicial del campo.\n"
        "Los valores válidos son:\n"
        "1 Activo\n"
        "2 Inactivo\n"
        "Este campo debe diligenciarse según corresponda."
    )

    result = recognizer.recognize(text, rule)

    assert values_as_tuples(rule) == [
        ("1", "Activo"),
        ("2", "Inactivo"),
    ]

    assert result == (
        "Descripción inicial del campo.\n"
        "Este campo debe diligenciarse según corresponda."
    )


def test_recognizes_alphanumeric_codes_in_explicit_list(
    recognizer, rule
):
    text = (
        "El valor válido es:\n"
        "A01 Descripción uno\n"
        "B02 Descripción dos"
    )

    result = recognizer.recognize(text, rule)

    assert values_as_tuples(rule) == [
        ("A01", "Descripción uno"),
        ("B02", "Descripción dos"),
    ]
    assert result == ""


def test_recognizes_uppercase_alphabetic_codes(
    recognizer, rule
):
    text = (
        "Los valores válidos son:\n"
        "CC Cédula de ciudadanía\n"
        "CE Cédula de extranjería"
    )

    result = recognizer.recognize(text, rule)

    assert values_as_tuples(rule) == [
        ("CC", "Cédula de ciudadanía"),
        ("CE", "Cédula de extranjería"),
    ]
    assert result == ""


def test_accepts_blank_lines_between_explicit_items(
    recognizer, rule
):
    text = (
        "Los valores válidos son:\n"
        "1 Primero\n"
        "\n"
        "2 Segundo\n"
        "\n"
        "3 Tercero"
    )

    result = recognizer.recognize(text, rule)

    assert values_as_tuples(rule) == [
        ("1", "Primero"),
        ("2", "Segundo"),
        ("3", "Tercero"),
    ]
    assert result == ""


def test_preserves_blank_lines_before_and_after_explicit_list(
    recognizer, rule
):
    text = (
        "Introducción.\n"
        "\n"
        "Los valores válidos son:\n"
        "1 Primero\n"
        "2 Segundo\n"
        "\n"
        "Instrucción posterior."
    )

    result = recognizer.recognize(text, rule)

    assert values_as_tuples(rule) == [
        ("1", "Primero"),
        ("2", "Segundo"),
    ]

    # _join_remaining normaliza los espacios exteriores
    # y une los fragmentos con un salto de línea.
    assert result == (
        "Introducción.\n"
        "Instrucción posterior."
    )


def test_does_not_consume_text_after_first_non_item(
    recognizer, rule
):
    text = (
        "Los valores válidos son:\n"
        "1 Primero\n"
        "2 Segundo\n"
        "No modificar este texto.\n"
        "3 Esta línea tampoco debe consumirse."
    )

    result = recognizer.recognize(text, rule)

    assert values_as_tuples(rule) == [
        ("1", "Primero"),
        ("2", "Segundo"),
    ]

    assert result == (
        "No modificar este texto.\n"
        "3 Esta línea tampoco debe consumirse."
    )


def test_does_not_create_values_when_explicit_marker_has_no_items(
    recognizer, rule
):
    text = (
        "Los valores válidos son:\n"
        "Sin elementos de lista."
    )

    result = recognizer.recognize(text, rule)

    assert rule.allowed_values == []
    assert result == text


# ============================================================
# DETECCIÓN DE RESPALDO
# ============================================================

def test_recognizes_fallback_list_with_three_items(
    recognizer, rule
):
    text = (
        "Descripción del campo.\n"
        "1 Primero\n"
        "2 Segundo\n"
        "3 Tercero\n"
        "Instrucción final."
    )

    result = recognizer.recognize(text, rule)

    assert values_as_tuples(rule) == [
        ("1", "Primero"),
        ("2", "Segundo"),
        ("3", "Tercero"),
    ]

    assert result == (
        "Descripción del campo.\n"
        "Instrucción final."
    )


def test_does_not_recognize_fallback_list_with_only_two_items(
    recognizer, rule
):
    text = (
        "1 Primero\n"
        "2 Segundo"
    )

    result = recognizer.recognize(text, rule)

    assert rule.allowed_values == []
    assert result == text


def test_recognizes_fallback_list_with_alphanumeric_codes(
    recognizer, rule
):
    text = (
        "A01 Primero\n"
        "B02 Segundo\n"
        "C03 Tercero"
    )

    result = recognizer.recognize(text, rule)

    assert values_as_tuples(rule) == [
        ("A01", "Primero"),
        ("B02", "Segundo"),
        ("C03", "Tercero"),
    ]
    assert result == ""


def test_selects_longest_fallback_sequence(recognizer, rule):
    text = (
        "1 Lista corta\n"
        "2 Segundo elemento\n"
        "\n"
        "Texto intermedio.\n"
        "A01 Lista larga uno\n"
        "A02 Lista larga dos\n"
        "A03 Lista larga tres\n"
        "A04 Lista larga cuatro"
    )

    result = recognizer.recognize(text, rule)

    assert values_as_tuples(rule) == [
        ("A01", "Lista larga uno"),
        ("A02", "Lista larga dos"),
        ("A03", "Lista larga tres"),
        ("A04", "Lista larga cuatro"),
    ]

    assert result == (
        "1 Lista corta\n"
        "2 Segundo elemento\n"
        "\n"
        "Texto intermedio."
    )


def test_recognizes_fallback_sequence_at_end_of_text(
    recognizer, rule
):
    text = (
        "Descripción.\n"
        "1 Primero\n"
        "2 Segundo\n"
        "3 Tercero"
    )

    result = recognizer.recognize(text, rule)

    assert len(rule.allowed_values) == 3
    assert result == "Descripción."


def test_does_not_recognize_normal_words_as_fallback_codes(
    recognizer, rule
):
    text = (
        "Activo descripción\n"
        "Inactivo descripción\n"
        "Pendiente descripción"
    )

    result = recognizer.recognize(text, rule)

    assert rule.allowed_values == []
    assert result == text


# ============================================================
# ELIMINACIÓN DE DUPLICADOS
# ============================================================

def test_removes_exact_duplicate_codes_in_explicit_list(
    recognizer, rule
):
    text = (
        "Los valores válidos son:\n"
        "1 Activo\n"
        "1 Activo\n"
        "2 Inactivo"
    )

    recognizer.recognize(text, rule)

    assert values_as_tuples(rule) == [
        ("1", "Activo"),
        ("2", "Inactivo"),
    ]

    assert rule.unparsed_fragments == []


def test_preserves_first_label_when_code_has_different_labels(
    recognizer, rule
):
    text = (
        "Los valores válidos son:\n"
        "1 Activo\n"
        "1 Habilitado"
    )

    recognizer.recognize(text, rule)

    assert values_as_tuples(rule) == [
        ("1", "Activo"),
    ]

    assert len(rule.unparsed_fragments) == 1

    assert (
        "Código '1' con descripciones diferentes"
        in rule.unparsed_fragments[0]
    )


def test_does_not_register_same_inconsistency_twice(rule):
    values = [
        AllowedValue(code="1", label="Activo"),
        AllowedValue(code="1", label="Habilitado"),
        AllowedValue(code="1", label="Habilitado"),
    ]

    result = _dedupe(values, rule)

    assert [
        (value.code, value.label)
        for value in result
    ] == [
        ("1", "Activo"),
    ]

    assert len(rule.unparsed_fragments) == 1


# ============================================================
# UNIÓN DEL TEXTO RESTANTE
# ============================================================

@pytest.mark.parametrize(
    ("before", "after", "expected"),
    [
        ("", "", ""),
        ("Texto anterior", "", "Texto anterior"),
        ("", "Texto posterior", "Texto posterior"),
        (
            " Texto anterior ",
            " Texto posterior ",
            "Texto anterior\nTexto posterior",
        ),
        (
            "   ",
            "Texto posterior",
            "Texto posterior",
        ),
    ],
)
def test_join_remaining(before, after, expected):
    result = ListRecognizer._join_remaining(
        before,
        after,
    )

    assert result == expected


# ============================================================
# EXTRACCIÓN DIRECTA DE BLOQUES
# ============================================================

def test_explicit_list_preserves_text_before_first_item(
    recognizer, rule
):
    block = (
        "Texto introductorio.\n"
        "1 Activo\n"
        "2 Inactivo"
    )

    result = recognizer._extract_from_block(
        block,
        rule,
    )

    assert values_as_tuples(rule) == [
        ("1", "Activo"),
        ("2", "Inactivo"),
    ]

    assert result == "Texto introductorio."


def test_explicit_list_preserves_pending_blank_lines_and_following_text(
    recognizer, rule
):
    block = (
        "1 Primero\n"
        "\n"
        "2 Segundo\n"
        "\n"
        "Instrucción posterior.\n"
        "3 Esta línea tampoco pertenece a la lista."
    )

    result = recognizer._extract_from_block(
        block,
        rule,
    )

    assert values_as_tuples(rule) == [
        ("1", "Primero"),
        ("2", "Segundo"),
    ]

    assert result == (
        "\n"
        "Instrucción posterior.\n"
        "3 Esta línea tampoco pertenece a la lista."
    )
