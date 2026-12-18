from quality_data.rules.population.participante_pais_nacimiento import (
    ParticipantePaisNacimientoCeroRule,
    ParticipantePaisNacimientoVacioRule,
    ParticipanteEmailInstitucionalRule,
    ParticipanteMunicipioNacimientoVacioRule,
    ParticipanteEmailPersonalRule,
    ParticipanteTipoDocumentoInvalidoRule,
    ParticipanteNumeroDocumentoNoNumericoRule,
    ParticipanteDocumentoNoCoincideFechaNacimientoRule,
    ParticipanteNumeroDocumentoCaracteresInvalidosRule,
    ParticipanteTarjetaIdentidadFechaInvalidaRule,
)


def get_population_rules():
    return [
        ParticipantePaisNacimientoCeroRule(),
        ParticipantePaisNacimientoVacioRule(),
        ParticipanteEmailInstitucionalRule(),
        ParticipanteMunicipioNacimientoVacioRule(),
        ParticipanteEmailPersonalRule(),
        ParticipanteTipoDocumentoInvalidoRule(),
        ParticipanteNumeroDocumentoNoNumericoRule(),
        ParticipanteDocumentoNoCoincideFechaNacimientoRule(),
        ParticipanteNumeroDocumentoCaracteresInvalidosRule(),
        ParticipanteTarjetaIdentidadFechaInvalidaRule(),
    ]