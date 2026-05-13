import os
from pathlib import Path

import psycopg2


DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:2709@localhost:5432/busca_voos",
)


def main():
    schema = Path("schema.sql").read_text(encoding="utf-8")
    with psycopg2.connect(DATABASE_URL) as conn:
        with conn.cursor() as cursor:
            cursor.execute(schema)
    print("Banco inicializado com sucesso.")


if __name__ == "__main__":
    main()
