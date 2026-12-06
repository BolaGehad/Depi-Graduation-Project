"""
tests/test_utils.py
-------------------
Unit tests for Settings, DatabasePoolManager, and structured logger.
"""

from unittest.mock import patch
from src.utils.config import Settings, get_settings
from src.utils.db import DatabasePoolManager
from src.utils.logger import get_logger


def test_settings_effective_db_uri():
    s = Settings(
        POSTGRES_HOST="db-host",
        POSTGRES_PORT=5433,
        POSTGRES_DB="test_db",
        POSTGRES_USER="u",
        POSTGRES_PASSWORD="p",
        POSTGRES_URI=None,
    )
    assert s.effective_db_uri == "postgresql+psycopg2://u:p@db-host:5433/test_db"

    s_override = Settings(POSTGRES_URI="postgresql+psycopg2://custom:pw@host:5432/custom")
    assert s_override.effective_db_uri == "postgresql+psycopg2://custom:pw@host:5432/custom"


def test_get_settings_singleton():
    get_settings.cache_clear()
    s1 = get_settings()
    s2 = get_settings()
    assert s1 is s2


def test_logger_creation_and_idempotency():
    logger1 = get_logger("test_unit_logger", log_level="DEBUG")
    handler_count = len(logger1.handlers)
    logger2 = get_logger("test_unit_logger", log_level="INFO")
    assert logger1 is logger2
    assert len(logger2.handlers) == handler_count


def test_db_pool_manager_switches_uri_when_different():
    """Regression test for F-10: passing a new URI must re-initialize the pool."""
    DatabasePoolManager.reset()
    with patch("src.utils.db.pool.ThreadedConnectionPool"), patch("src.utils.db.create_engine"):
        mgr1 = DatabasePoolManager("postgresql+psycopg2://u:p@host1:5432/db1")
        assert mgr1._uri == "postgresql+psycopg2://u:p@host1:5432/db1"

        mgr2 = DatabasePoolManager("postgresql+psycopg2://u:p@host2:5432/db2")
        assert mgr2._uri == "postgresql+psycopg2://u:p@host2:5432/db2"
    DatabasePoolManager.reset()
