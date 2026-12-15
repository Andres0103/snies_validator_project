
from quality_data.repositories.academic_repository import AcademicRepository
from quality_data.rules import get_all_quality_rules

from quality_data.rules.academic.inscrito_programa_tiene_inscrito import (
    InscritoProgramaTieneInscritoRule,
)

from quality_data.rules.academic.inscrito_programa_matriculado_anterior import (
    InscritoProgramaMatriculadoAnteriorRule,
)

from quality_data.rules.academic.inscrito_programa_primer_curso_anterior import (
    InscritoProgramaPrimerCursoAnteriorRule,
)


def test_registers_academic_quality_rules():

    repository = AcademicRepository(
        connection_factory=lambda: None
    )

    rules = get_all_quality_rules(repository)

    rule_ids = [rule.rule_id for rule in rules]

    assert "RI_011" in rule_ids
    assert "RI_017" in rule_ids
    assert "RI_023" in rule_ids


def test_injects_repository_into_inscrito_programa_rule():

    repository = AcademicRepository(
        connection_factory=lambda: None
    )

    rules = get_all_quality_rules(repository)

    inscrito_rule = next(
        rule
        for rule in rules
        if rule.rule_id == "RI_011"
    )

    assert isinstance(
        inscrito_rule,
        InscritoProgramaTieneInscritoRule,
    )

    assert inscrito_rule.academic_repository is repository


def test_injects_repository_into_matriculation_rule():

    repository = AcademicRepository(
        connection_factory=lambda: None
    )

    rules = get_all_quality_rules(repository)

    matriculation_rule = next(
        rule
        for rule in rules
        if rule.rule_id == "RI_017"
    )

    assert isinstance(
        matriculation_rule,
        InscritoProgramaMatriculadoAnteriorRule,
    )

    assert matriculation_rule.academic_repository is repository


def test_injects_repository_into_first_course_rule():

    repository = AcademicRepository(
        connection_factory=lambda: None
    )

    rules = get_all_quality_rules(repository)

    first_course_rule = next(
        rule
        for rule in rules
        if rule.rule_id == "RI_023"
    )

    assert isinstance(
        first_course_rule,
        InscritoProgramaPrimerCursoAnteriorRule,
    )

    assert first_course_rule.academic_repository is repository
