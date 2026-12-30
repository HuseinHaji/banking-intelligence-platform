import pytest
from banking_pipeline.config import DatabaseConfig


@pytest.fixture
def configured(monkeypatch):
    monkeypatch.setenv("POSTGRES_DB", "test_db")
    monkeypatch.setenv("POSTGRES_USER", "test_user")
    monkeypatch.setenv("POSTGRES_PASSWORD", "test_password")
    monkeypatch.delenv("DB_HOST", raising=False)
    monkeypatch.delenv("DB_PORT", raising=False)


def test_defaults_and_connection_arguments(configured):
    config = DatabaseConfig.from_env()
    assert config.connect_kwargs() == {
        "host": "127.0.0.1", "port": 5433, "dbname": "test_db",
        "user": "test_user", "password": "test_password", "connect_timeout": 10,
    }


def test_host_and_port_overrides(configured, monkeypatch):
    monkeypatch.setenv("DB_HOST", "postgres")
    monkeypatch.setenv("DB_PORT", "5432")
    config = DatabaseConfig.from_env()
    assert (config.host, config.port) == ("postgres", 5432)


@pytest.mark.parametrize("port", ["abc", "0", "65536"])
def test_invalid_port(configured, monkeypatch, port):
    monkeypatch.setenv("DB_PORT", port)
    with pytest.raises(ValueError, match="DB_PORT"):
        DatabaseConfig.from_env()


def test_missing_required_variables(monkeypatch):
    for key in ("POSTGRES_DB", "POSTGRES_USER", "POSTGRES_PASSWORD"):
        monkeypatch.delenv(key, raising=False)
    with pytest.raises(ValueError, match="POSTGRES_DB, POSTGRES_USER, POSTGRES_PASSWORD"):
        DatabaseConfig.from_env()
