
from quality_data.repositories.academic_repository import AcademicRepository
from quality_data.rules import get_all_quality_rules
from quality_data.services.quality_validation_service import (
    QualityValidationService,
)


def build_quality_validation_service() -> QualityValidationService:
    """
    Construye el servicio de calidad con sus dependencias.
    """

    academic_repository = AcademicRepository()

    rules = get_all_quality_rules(
        academic_repository
    )

    return QualityValidationService(rules)
