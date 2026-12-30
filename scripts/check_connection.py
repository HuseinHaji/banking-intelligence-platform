"""Check the configured PostgreSQL connection without writing data."""
import psycopg
from banking_pipeline.config import DatabaseConfig


def main():
    with psycopg.connect(**DatabaseConfig.from_env().connect_kwargs()) as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT 1")
            assert cursor.fetchone() == (1,)
    print("Database connection successful")


if __name__ == "__main__":
    main()
