from rules.template_profiles import (
    load_template_profiles,
    detect_templates,
)


def test_recurso_historico_profile_exists():

    profiles = load_template_profiles()

    assert "RECURSO_HISTORICO" in profiles["templates"]


def test_recurso_historico_has_two_required_sheets():

    profiles = load_template_profiles()

    profile = profiles["templates"]["RECURSO_HISTORICO"]

    assert profile["main_sheet"] == "RECURSO_HISTORICO"

    assert profile["sheets"] == [
        "RECURSO_HISTORICO",
        "RECURSO_HISTORICO_VOLUM_PUBLIC",
    ]


def test_recurso_historico_is_detected():

    sheets = [
        "RECURSO_HISTORICO",
        "RECURSO_HISTORICO_VOLUM_PUBLIC",
        "INFO",
    ]

    detected = detect_templates(sheets)

    assert "RECURSO_HISTORICO" in detected