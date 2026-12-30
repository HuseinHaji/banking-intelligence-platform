"""Shared, environment-driven PostgreSQL configuration."""

import os
from dataclasses import dataclass, field


@dataclass(frozen=True)
class DatabaseConfig:
    host: str
    port: int
    dbname: str
    user: str
    password: str = field(repr=False)

    @classmethod
    def from_env(cls):
        required = ("POSTGRES_DB", "POSTGRES_USER", "POSTGRES_PASSWORD")
        missing = [key for key in required if not os.environ.get(key)]
        if missing:
            raise ValueError(f"Missing required environment variables: {', '.join(missing)}")
        try:
            port = int(os.environ.get("DB_PORT", "5433"))
        except ValueError as exc:
            raise ValueError("DB_PORT must be an integer") from exc
        if not 1 <= port <= 65535:
            raise ValueError("DB_PORT must be between 1 and 65535")
        return cls(os.environ.get("DB_HOST", "127.0.0.1"), port,
                   os.environ["POSTGRES_DB"], os.environ["POSTGRES_USER"],
                   os.environ["POSTGRES_PASSWORD"])

    def connect_kwargs(self):
        return {"host": self.host, "port": self.port, "dbname": self.dbname,
                "user": self.user, "password": self.password, "connect_timeout": 10}


def dbt_schema():
    """Return the dbt target schema shared by profiles and legacy readers."""
    return os.environ.get("DBT_SCHEMA", "analytics")
