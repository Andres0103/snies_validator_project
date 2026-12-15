
from unittest.mock import Mock

from quality_data.context.load_context import LoadContext
from quality_data.services.quality_validation_service import (
    QualityValidationService,
)


def test_service_executes_registered_rules():

    context = LoadContext(load_id="test-001")

    rule_one = Mock()
    rule_one.rule_id = "RULE_001"
    rule_one.validate.return_value = []

    rule_two = Mock()
    rule_two.rule_id = "RULE_002"
    rule_two.validate.return_value = []

    service = QualityValidationService(
        rules=[rule_one, rule_two]
    )

    issues = service.validate(context)

    assert issues == []

    rule_one.validate.assert_called_once_with(context)
    rule_two.validate.assert_called_once_with(context)


def test_service_consolidates_rule_results():

    context = LoadContext(load_id="test-002")

    issue = Mock()

    rule = Mock()
    rule.rule_id = "RULE_001"
    rule.validate.return_value = [issue]

    service = QualityValidationService(
        rules=[rule]
    )

    issues = service.validate(context)

    assert len(issues) == 1
    assert issues[0] is issue


def test_service_propagates_rule_execution_errors():

    context = LoadContext(load_id="test-003")

    rule = Mock()
    rule.rule_id = "RULE_001"
    rule.validate.side_effect = RuntimeError(
        "Error interno de validación"
    )

    service = QualityValidationService(
        rules=[rule]
    )

    try:
        service.validate(context)
        assert False, "Se esperaba una excepción"

    except RuntimeError as error:
        assert str(error) == "Error interno de validación"
