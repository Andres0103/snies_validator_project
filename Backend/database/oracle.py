
import os

import oracledb
from dotenv import load_dotenv

load_dotenv()
print("Usuario:", repr(os.getenv("ORACLE_USER")))
print("Contraseña cargada:", bool(os.getenv("ORACLE_PASSWORD")))
print("Longitud contraseña:", len(os.getenv("ORACLE_PASSWORD", "")))
print("DSN cargado:", bool(os.getenv("ORACLE_DSN")))


def get_connection():

    return oracledb.connect(
        user=os.getenv("ORACLE_USER"),
        password=os.getenv("ORACLE_PASSWORD"),
        dsn=os.getenv("ORACLE_DSN"),
        wallet_location="SYSTEM",
        ssl_server_dn_match=True,
    )


def test_connection():

    connection = None

    try:
        connection = get_connection()

        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT
                    USER,
                    SYSDATE
                FROM DUAL
            """)

            result = cursor.fetchone()

            print("Conexión exitosa")
            print("Usuario:", result[0])
            print("Fecha Oracle:", result[1])

    finally:
        if connection:
            connection.close()


if __name__ == "__main__":
    test_connection()
