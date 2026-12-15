
import pytest

from validators.row_validator import validate_business_rule


def test_pueblo_indigena_requerido_cuando_grupo_es_indigena():
    params = {
        "conditions": [
            {
                "when": {
                    "column": "ID_GRUPO_ETNICO",
                    "operator": "eq",
                    "value": 1,
                },
                "forbidden_values": [0],
                "message": "Debe informar el pueblo indígena.",
            }
        ]
    }

    issues = validate_business_rule(
        "conditional_allowed_values",
        params,
        0,
        {"ID_GRUPO_ETNICO": 1},
    )

    assert len(issues) == 1


def test_pueblo_indigena_debe_ser_cero_si_no_es_indigena():
    params = {
        "conditions": [
            {
                "when": {
                    "column": "ID_GRUPO_ETNICO",
                    "operator": "in",
                    "values": [0, 2, 3, 4],
                },
                "allowed_values": [0],
                "message": "Debe ser cero.",
            }
        ]
    }

    issues = validate_business_rule(
        "conditional_allowed_values",
        params,
        5,
        {"ID_GRUPO_ETNICO": 2},
    )

    assert len(issues) == 1


def test_comunidad_negra_requerida_cuando_grupo_es_dos():
    params = {
        "conditions": [
            {
                "when": {
                    "column": "ID_GRUPO_ETNICO",
                    "operator": "eq",
                    "value": 2,
                },
                "forbidden_values": [0],
                "message": "Debe informar la comunidad negra.",
            }
        ]
    }

    issues = validate_business_rule(
        "conditional_allowed_values",
        params,
        0,
        {"ID_GRUPO_ETNICO": 2},
    )

    assert len(issues) == 1


def test_comunidad_negra_debe_ser_cero_si_grupo_no_es_dos():
    params = {
        "conditions": [
            {
                "when": {
                    "column": "ID_GRUPO_ETNICO",
                    "operator": "in",
                    "values": [0, 1, 3, 4],
                },
                "allowed_values": [0],
                "message": "Debe ser cero.",
            }
        ]
    }

    issues = validate_business_rule(
        "conditional_allowed_values",
        params,
        3,
        {"ID_GRUPO_ETNICO": 1},
    )

    assert len(issues) == 1


@pytest.mark.parametrize("persona", [0, 2])
def test_tipo_discapacidad_debe_ser_cero_si_no_tiene_discapacidad(persona):
    params = {
        "conditions": [
            {
                "when": {
                    "column": "PERSONA_CON_DISCAPACIDAD",
                    "operator": "in",
                    "values": [0, 2],
                },
                "allowed_values": [0],
                "message": "Debe ser cero.",
            }
        ]
    }

    issues = validate_business_rule(
        "conditional_allowed_values",
        params,
        3,
        {"PERSONA_CON_DISCAPACIDAD": persona},
    )

    assert len(issues) == 1


def test_tipo_discapacidad_requerido_si_tiene_discapacidad():
    params = {
        "conditions": [
            {
                "when": {
                    "column": "PERSONA_CON_DISCAPACIDAD",
                    "operator": "eq",
                    "value": 1,
                },
                "forbidden_values": [0],
                "message": "Debe informar el tipo de discapacidad.",
            }
        ]
    }

    issues = validate_business_rule(
        "conditional_allowed_values",
        params,
        0,
        {"PERSONA_CON_DISCAPACIDAD": 1},
    )

    assert len(issues) == 1


def test_no_reporta_error_si_la_combinacion_es_correcta():
    params = {
        "conditions": [
            {
                "when": {
                    "column": "ID_GRUPO_ETNICO",
                    "operator": "eq",
                    "value": 1,
                },
                "forbidden_values": [0],
                "message": "Debe informar el pueblo indígena.",
            }
        ]
    }

    issues = validate_business_rule(
        "conditional_allowed_values",
        params,
        5,
        {"ID_GRUPO_ETNICO": 1},
    )

    assert len(issues) == 0
