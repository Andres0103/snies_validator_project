
from collections.abc import Callable
from typing import Any

from database.oracle import get_connection


class AcademicRepository:

    def __init__(self, connection_factory: Callable[[], Any] | None = None):
        self.connection_factory = connection_factory or get_connection

    def has_inscrito(
        self,
        document: str,
        document_type: str,
        snies_program_code: str,
        period: str,
    ) -> bool:
        """
        Comprueba si existe un inscrito en VW_INSCRITO
        para la persona, programa y periodo indicados.
        """

        sql = """
            SELECT 1
            FROM GOLD_MAESTRO.VW_INSCRITO INS
            WHERE INS.DOCUMENTO = :document
              AND INS.TIPO_DOCUMENTO = :document_type
              AND INS.PERIODO = :period
              AND INS.COD_SNIES = :snies_program_code
              AND ROWNUM = 1
        """

        connection = None

        try:
            connection = self.connection_factory()

            with connection.cursor() as cursor:
                cursor.execute(
                    sql,
                    {
                        "document": str(document).strip(),
                        "document_type": str(document_type).strip().upper(),
                        "snies_program_code": str(snies_program_code).strip(),
                        "period": str(period).strip(),
                    },
                )

                return cursor.fetchone() is not None

        finally:
            if connection is not None:
                connection.close()

    def has_inscrito_on_or_before_admission(
        self,
        document: str,
        document_type: str,
        period: str,
    ) -> bool:
        """
        Comprueba si existe un registro de inscripción para la persona
        en un periodo menor o igual al periodo de admisión.

        Se utiliza para la regla RA_009.
        """

        sql = """
            SELECT 1
            FROM GOLD_MAESTRO.VW_INSCRITO INS
            WHERE TRIM(INS.DOCUMENTO) = :document
              AND UPPER(TRIM(INS.TIPO_DOCUMENTO)) = :document_type
              AND TO_NUMBER(
                    REPLACE(TRIM(INS.PERIODO), '-', '')
                  ) <= TO_NUMBER(
                    REPLACE(:period, '-', '')
                  )
              AND ROWNUM = 1
        """

        connection = None

        try:
            connection = self.connection_factory()

            with connection.cursor() as cursor:
                cursor.execute(
                    sql,
                    {
                        "document": str(document).strip(),
                        "document_type": str(document_type).strip().upper(),
                        "period": str(period).strip(),
                    },
                )

                return cursor.fetchone() is not None

        finally:
            if connection is not None:
                connection.close()

    def has_first_course_before(
        self,
        document: str,
        document_type: str,
        snies_program_code: str,
        period: str,
    ) -> bool:
        """
        Comprueba si el admitido ya tiene una matrícula
        en un periodo anterior para el mismo programa.

        Se utiliza como criterio operativo para RA_005.
        """

        sql = """
            SELECT 1
            FROM ACADEMICO_GOLD.MATRICULADOS_REGIONES_ACT M
            WHERE TRIM(M.INDIVIDUO) = :document
              AND UPPER(TRIM(M.TIPODOCUM)) = :document_type
              AND TRIM(TO_CHAR(M.CODIGOPROG)) = :snies_program_code
              AND TO_NUMBER(
                    REPLACE(TRIM(M.SEMESTRE), '-', '')
                  ) < TO_NUMBER(
                    REPLACE(:period, '-', '')
                  )
              AND ROWNUM = 1
        """

        connection = None

        try:
            connection = self.connection_factory()

            with connection.cursor() as cursor:
                cursor.execute(
                    sql,
                    {
                        "document": str(document).strip(),
                        "document_type": str(document_type).strip().upper(),
                        "snies_program_code": str(snies_program_code).strip(),
                        "period": str(period).strip(),
                    },
                )

                return cursor.fetchone() is not None

        finally:
            if connection is not None:
                connection.close()

    def has_matriculation_before(
        self,
        document: str,
        document_type: str,
        program_code: str,
        period: str,
    ) -> bool:
        """
        Comprueba si existe una matrícula anterior al periodo
        indicado para la misma persona y el mismo programa.

        Compara CODIGOPROG de MATRICULADOS_REGIONES_ACT
        con el código interno del programa recibido.
        """

        sql = """
            SELECT 1
            FROM ACADEMICO_GOLD.MATRICULADOS_REGIONES_ACT M
            WHERE TRIM(M.INDIVIDUO) = :document
              AND UPPER(TRIM(M.TIPODOCUM)) = :document_type
              AND TRIM(TO_CHAR(M.CODIGOPROG)) = :program_code
              AND TO_NUMBER(
                    REPLACE(TRIM(M.SEMESTRE), '-', '')
                  ) < TO_NUMBER(
                    REPLACE(:period, '-', '')
                  )
              AND ROWNUM = 1
        """

        connection = None

        try:
            connection = self.connection_factory()

            with connection.cursor() as cursor:
                cursor.execute(
                    sql,
                    {
                        "document": str(document).strip(),
                        "document_type": str(document_type).strip().upper(),
                        "program_code": str(program_code).strip(),
                        "period": str(period).strip(),
                    },
                )

                return cursor.fetchone() is not None

        finally:
            if connection is not None:
                connection.close()

    def has_graduated_before(
        self,
        document: str,
        document_type: str,
        snies_program_code: str,
        period: str,
    ) -> bool:
        """
        Comprueba si una persona ya se graduó del mismo programa
        en un semestre anterior al periodo indicado.
        """

        sql = """
            SELECT 1
            FROM ACADEMICO_GOLD.GRADUADOS_MODIFICADO G
            INNER JOIN GOLD_MAESTRO.DATOS_ALUMNO DA
                ON TRIM(DA.DOCUMENTO) = TRIM(G.CEDULA)
            INNER JOIN GOLD_MAESTRO.DEPENDENCIA D
                ON TRIM(D.COD_PROGRAMA) = TRIM(G.CODPROGRAMA)
            WHERE TRIM(G.CEDULA) = :document
              AND UPPER(TRIM(DA.TIPO_DOCUMENTO)) = :document_type
              AND TRIM(D.COD_SNIES) = :snies_program_code
              AND TO_NUMBER(G.SEMESTRE_GRADO)
                  < TO_NUMBER(REPLACE(:period, '-', ''))
              AND ROWNUM = 1
        """

        connection = None

        try:
            connection = self.connection_factory()

            with connection.cursor() as cursor:
                cursor.execute(
                    sql,
                    {
                        "document": str(document).strip(),
                        "document_type": str(document_type).strip().upper(),
                        "snies_program_code": str(snies_program_code).strip(),
                        "period": str(period).strip(),
                    },
                )

                return cursor.fetchone() is not None

        finally:
            if connection is not None:
                connection.close()

    def has_graduated_before_admission(
        self,
        document: str,
        document_type: str,
        period: str,
    ) -> bool:
        """
        Comprueba si la persona tiene un registro de graduación
        en un semestre anterior al periodo de admisión.

        No compara el programa.
        """

        sql = """
            SELECT 1
            FROM GOLD_MAESTRO.DATOS_ALUMNO DA
            INNER JOIN ACADEMICO_GOLD.GRADUADOS_MODIFICADO G
                ON TRIM(G.CEDULA) = TRIM(DA.DOCUMENTO)
            WHERE TRIM(DA.DOCUMENTO) = :document
              AND UPPER(TRIM(DA.TIPO_DOCUMENTO)) = :document_type
              AND TO_NUMBER(G.SEMESTRE_GRADO)
                  < TO_NUMBER(REPLACE(:period, '-', ''))
              AND ROWNUM = 1
        """

        connection = None

        try:
            connection = self.connection_factory()

            with connection.cursor() as cursor:
                cursor.execute(
                    sql,
                    {
                        "document": str(document).strip(),
                        "document_type": str(document_type).strip().upper(),
                        "period": str(period).strip(),
                    },
                )

                return cursor.fetchone() is not None

        finally:
            if connection is not None:
                connection.close()

    def has_admission_after_matriculation(
        self,
        document: str,
        document_type: str,
        snies_program_code: str,
        period: str,
    ) -> bool:
        """
        Comprueba si existe una admisión posterior al periodo
        de matrícula para la misma persona y el mismo programa.
        """

        sql = """
            SELECT 1
            FROM GOLD_MAESTRO.VW_ADMITIDO ADM
            WHERE TRIM(ADM.DOCUMENTO) = :document
              AND UPPER(TRIM(ADM.TIPO_DOCUMENTO)) = :document_type
              AND TRIM(TO_CHAR(ADM.COD_PROGRAMA)) = :snies_program_code
              AND TO_NUMBER(
                    REPLACE(TRIM(ADM.PERIODO), '-', '')
                  ) > TO_NUMBER(
                    REPLACE(:period, '-', '')
                  )
              AND ROWNUM = 1
        """

        connection = None

        try:
            connection = self.connection_factory()

            with connection.cursor() as cursor:
                cursor.execute(
                    sql,
                    {
                        "document": str(document).strip(),
                        "document_type": str(document_type).strip().upper(),
                        "snies_program_code": str(snies_program_code).strip(),
                        "period": str(period).strip(),
                    },
                )

                return cursor.fetchone() is not None

        finally:
            if connection is not None:
                connection.close()

    def has_matriculation_in_program(
        self,
        document: str,
        document_type: str,
        snies_program_code: str,
    ) -> bool:
        """
        Comprueba si una persona tiene al menos un registro
        de matrícula en el mismo programa SNIES.
        """

        sql = """
            SELECT 1
            FROM ACADEMICO_GOLD.MATRICULADOS_REGIONES_ACT M
            INNER JOIN GOLD_MAESTRO.DEPENDENCIA D
                ON TRIM(D.COD_PROGRAMA) = TRIM(TO_CHAR(M.CODIGOPROG))
            WHERE TRIM(M.INDIVIDUO) = :document
              AND UPPER(TRIM(M.TIPODOCUM)) = :document_type
              AND TRIM(D.COD_SNIES) = :snies_program_code
              AND ROWNUM = 1
        """

        connection = None

        try:
            connection = self.connection_factory()

            with connection.cursor() as cursor:
                cursor.execute(
                    sql,
                    {
                        "document": str(document).strip(),
                        "document_type": str(document_type).strip().upper(),
                        "snies_program_code": str(snies_program_code).strip(),
                    },
                )

                return cursor.fetchone() is not None

        finally:
            if connection is not None:
                connection.close()

    def is_undergraduate_program(self, snies_program_code: str) -> bool:
        """
        Comprueba si el programa asociado al código SNIES
        está clasificado como PREGRADO en DEPENDENCIA.
        """

        sql = """
            SELECT 1
            FROM GOLD_MAESTRO.DEPENDENCIA D
            WHERE TRIM(D.COD_SNIES) = :snies_program_code
              AND UPPER(TRIM(D.TIPO_PROGRAMA)) = 'PREGRADO'
              AND ROWNUM = 1
        """

        connection = None

        try:
            connection = self.connection_factory()

            with connection.cursor() as cursor:
                cursor.execute(
                    sql,
                    {
                        "snies_program_code": str(snies_program_code).strip(),
                    },
                )

                return cursor.fetchone() is not None

        finally:
            if connection is not None:
                connection.close()

    def has_inscrito_after_graduation(
        self,
        document: str,
        document_type: str,
        snies_program_code: str,
        graduation_period: str,
    ) -> bool:
        """
        Comprueba si una persona registra una inscripción en el mismo
        programa en un periodo posterior al de su graduación.
        """

        sql = """
            SELECT 1
            FROM GOLD_MAESTRO.VW_INSCRITO INS
            WHERE TRIM(INS.DOCUMENTO) = :document
              AND UPPER(TRIM(INS.TIPO_DOCUMENTO)) = :document_type
              AND TRIM(INS.COD_SNIES) = :snies_program_code
              AND TO_NUMBER(
                    REPLACE(TRIM(INS.PERIODO), '-', '')
                  ) > TO_NUMBER(
                    REPLACE(:graduation_period, '-', '')
                  )
              AND ROWNUM = 1
        """

        connection = None

        try:
            connection = self.connection_factory()

            with connection.cursor() as cursor:
                cursor.execute(
                    sql,
                    {
                        "document": str(document).strip(),
                        "document_type": str(document_type).strip().upper(),
                        "snies_program_code": str(snies_program_code).strip(),
                        "graduation_period": str(graduation_period).strip(),
                    },
                )

                return cursor.fetchone() is not None

        finally:
            if connection is not None:
                connection.close()

    def has_inscrito_after_matriculation(
        self,
        document: str,
        document_type: str,
        snies_program_code: str,
        period: str,
    ) -> bool:
        """
        Comprueba si una persona tiene una inscripción posterior
        al periodo de matrícula en el mismo programa.

        Se utiliza para la regla RM_062.
        """

        sql = """
            SELECT 1
            FROM GOLD_MAESTRO.VW_INSCRITO INS
            WHERE TRIM(INS.DOCUMENTO) = :document
              AND UPPER(TRIM(INS.TIPO_DOCUMENTO)) = :document_type
              AND TRIM(INS.COD_SNIES) = :snies_program_code
              AND TO_NUMBER(
                    REPLACE(TRIM(INS.PERIODO), '-', '')
                  ) > TO_NUMBER(
                    REPLACE(:period, '-', '')
                  )
              AND ROWNUM = 1
        """

        connection = None

        try:
            connection = self.connection_factory()

            with connection.cursor() as cursor:
                cursor.execute(
                    sql,
                    {
                        "document": str(document).strip(),
                        "document_type": str(document_type).strip().upper(),
                        "snies_program_code": str(snies_program_code).strip(),
                        "period": str(period).strip(),
                    },
                )

                return cursor.fetchone() is not None

        finally:
            if connection is not None:
                connection.close()
