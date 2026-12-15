
from quality_data.repositories.academic_repository import AcademicRepository

from quality_data.rules.academic import get_academic_rules
from quality_data.rules.population import get_population_rules


def get_all_quality_rules(
    academic_repository: AcademicRepository,
):
    return (
        get_academic_rules(academic_repository)
        + get_population_rules()
    )
