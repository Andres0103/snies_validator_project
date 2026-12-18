
from quality_data.repositories.academic_repository import AcademicRepository

from quality_data.rules.academic.inscrito_programa_tiene_inscrito import (
    InscritoProgramaTieneInscritoRule,
)

from quality_data.rules.academic.inscrito_programa_matriculado_anterior import (
    InscritoProgramaMatriculadoAnteriorRule,
)

from quality_data.rules.academic.inscrito_programa_primer_curso_anterior import (
    InscritoProgramaPrimerCursoAnteriorRule,
)

from quality_data.rules.academic.inscrito_programa_graduado_anterior import (
    InscritoProgramaGraduadoAnteriorRule,
)

from quality_data.rules.academic.admitido_graduado_anterior import (
    AdmitidoGraduadoAnteriorRule,
)

from quality_data.rules.academic.admitido_matriculado_anterior import (
    AdmitidoMatriculadoAnteriorRule,
)

from quality_data.rules.academic.admitido_no_reportado_como_inscrito import (
    AdmitidoNoReportadoComoInscritoRule,
)

from quality_data.rules.academic.admitido_primer_curso_anterior import (
    AdmitidoPrimerCursoAnteriorRule,
)

from quality_data.rules.academic.matriculado_derechos_matricula_invalido import (
    MatriculadoDerechosMatriculaInvalidoRule,
)

from quality_data.rules.academic.matriculado_graduado_anterior import (
    MatriculadoGraduadoAnteriorRule,
)

from quality_data.rules.academic.matriculado_fecha_nacimiento_vacia import (
    MatriculadoFechaNacimientoVaciaRule,
)

from quality_data.rules.academic.matriculado_admitido_posterior import (
    MatriculadoAdmitidoPosteriorRule,
)

from quality_data.rules.academic.graduado_no_reportado_como_matriculado import (
    GraduadoNoReportadoComoMatriculadoRule,
)

from quality_data.rules.academic.graduado_pregrado_saber_pro_vacio import (
    GraduadoPregradoSaberProVacioRule,
)

from quality_data.rules.academic.graduado_acta_grado_vacia import (
    GraduadoActaGradoVaciaRule,
)

from quality_data.rules.academic.graduado_fecha_grado_vacia import (
    GraduadoFechaGradoVaciaRule,
)

from quality_data.rules.academic.graduado_num_folio_vacio import (
    GraduadoNumFolioVacioRule,
)

from quality_data.rules.academic.graduado_inscrito_programa_posterior import (
    GraduadoInscritoProgramaPosteriorRule,
)


from quality_data.rules.academic.matriculado_primer_curso_anterior import (
    MatriculadoPrimerCursoAnteriorRule,
)

from quality_data.rules.academic.primer_curso_sin_matriculado import (
    PrimerCursoSinMatriculadoRule,
)

from quality_data.rules.academic.primer_curso_graduado_anterior import (
    PrimerCursoGraduadoAnteriorRule,
)

from quality_data.rules.academic.matriculado_inscrito_programa_posterior import (
    MatriculadoInscritoProgramaPosteriorRule,
)

def get_academic_rules(
    academic_repository: AcademicRepository,
):
    return [
        InscritoProgramaTieneInscritoRule(academic_repository),
        InscritoProgramaMatriculadoAnteriorRule(academic_repository),
        InscritoProgramaPrimerCursoAnteriorRule(academic_repository),
        InscritoProgramaGraduadoAnteriorRule(academic_repository),
        AdmitidoGraduadoAnteriorRule(academic_repository),
        AdmitidoMatriculadoAnteriorRule(academic_repository),
        AdmitidoPrimerCursoAnteriorRule(academic_repository),
        AdmitidoNoReportadoComoInscritoRule(academic_repository),
        MatriculadoDerechosMatriculaInvalidoRule(),
        MatriculadoGraduadoAnteriorRule(academic_repository),
        MatriculadoFechaNacimientoVaciaRule(),
        MatriculadoAdmitidoPosteriorRule(academic_repository),
        GraduadoNoReportadoComoMatriculadoRule(academic_repository),
        GraduadoPregradoSaberProVacioRule(academic_repository),
        GraduadoActaGradoVaciaRule(),
        GraduadoFechaGradoVaciaRule(),
        GraduadoNumFolioVacioRule(),
        GraduadoInscritoProgramaPosteriorRule(academic_repository),
        MatriculadoPrimerCursoAnteriorRule(academic_repository),
        PrimerCursoSinMatriculadoRule(academic_repository),
        PrimerCursoGraduadoAnteriorRule(academic_repository),
        MatriculadoInscritoProgramaPosteriorRule(academic_repository),
    ]
