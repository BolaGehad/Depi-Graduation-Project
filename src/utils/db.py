"""
src/utils/db.py
---------------
Thread-safe PostgreSQL connection pooling, context managers, and SQLAlchemy engine factory.
Provides robust transactional rollback and connection return guarantees.
"""

from contextlib import contextmanager
from typing import Any, Generator, Optional
try:
    import psycopg2
    from psycopg2 import pool
    from psycopg2.extras import RealDictCursor
except ImportError:
    psycopg2 = None
    pool = None
    RealDictCursor = None

try:
    from sqlalchemy import create_engine
    from sqlalchemy.engine import Engine
except ImportError:
    create_engine = None
    Engine = Any

from src.utils.config import get_settings
from src.utils.logger import get_logger

logger = get_logger("db_pool_manager")


class DatabasePoolManager:
    """Manages thread-safe psycopg2 connection pool and SQLAlchemy engine."""

    _instance: Optional["DatabasePoolManager"] = None
    _pool: Optional[pool.ThreadedConnectionPool] = None
    _engine: Optional[Engine] = None
    _uri: Optional[str] = None

    def __new__(cls, uri: Optional[str] = None) -> "DatabasePoolManager":
        if cls._instance is None:
            cls._instance = super(DatabasePoolManager, cls).__new__(cls)
            cls._instance._init_pool(uri)
        elif uri and uri != cls._instance._uri:
            cls.reset()
            cls._instance = super(DatabasePoolManager, cls).__new__(cls)
            cls._instance._init_pool(uri)
        return cls._instance

    def _init_pool(self, uri: Optional[str] = None) -> None:
        """Initializes the ThreadedConnectionPool and SQLAlchemy engine."""
        settings = get_settings()
        self._uri = uri or settings.effective_db_uri

        # Extract standard psycopg2 DSN without sqlalchemy dialect prefix
        dsn = self._uri
        if dsn.startswith("postgresql+psycopg2://"):
            dsn = dsn.replace("postgresql+psycopg2://", "postgresql://", 1)

        try:
            self._pool = pool.ThreadedConnectionPool(
                minconn=2,
                maxconn=20,
                dsn=dsn,
            )
            self._engine = create_engine(
                self._uri,
                pool_size=10,
                max_overflow=20,
                pool_pre_ping=True,
            )
            logger.info("Initialized PostgreSQL ThreadedConnectionPool (min=2, max=20).")
        except Exception as e:
            logger.warning(
                "Could not initialize live connection pool (host may be unreachable): %s",
                e,
            )
            self._pool = None
            self._engine = None

    @classmethod
    def reset(cls) -> None:
        """Closes all connections and resets singleton."""
        if cls._instance and cls._instance._pool:
            try:
                cls._instance._pool.closeall()
            except Exception:
                pass
        if cls._instance and cls._instance._engine:
            try:
                cls._instance._engine.dispose()
            except Exception:
                pass
        cls._instance = None

    def get_raw_connection(self) -> psycopg2.extensions.connection:
        """Borrows a connection from the pool."""
        if self._pool is None:
            # Fallback direct connection
            dsn = self._uri.replace("postgresql+psycopg2://", "postgresql://", 1)
            return psycopg2.connect(dsn)
        return self._pool.getconn()

    def return_connection(self, conn: psycopg2.extensions.connection) -> None:
        """Returns borrowed connection back to the pool."""
        if self._pool is not None:
            self._pool.putconn(conn)
        else:
            conn.close()

    def get_engine(self) -> Engine:
        """Returns SQLAlchemy engine instance."""
        if self._engine is None:
            self._engine = create_engine(self._uri, pool_pre_ping=True)
        return self._engine


@contextmanager
def get_db_connection(
    uri: Optional[str] = None,
) -> Generator[psycopg2.extensions.connection, None, None]:
    """
    Context manager that yields a psycopg2 database connection.
    Automatically commits on normal completion or rolls back on exception,
    always returning the connection safely back to the pool.
    """
    mgr = DatabasePoolManager(uri)
    conn = mgr.get_raw_connection()
    try:
        yield conn
        conn.commit()
    except Exception as e:
        conn.rollback()
        logger.error("Transaction failed and was rolled back: %s", e)
        raise
    finally:
        mgr.return_connection(conn)


@contextmanager
def get_db_cursor(
    uri: Optional[str] = None,
    cursor_factory: Any = RealDictCursor,
) -> Generator[psycopg2.extensions.cursor, None, None]:
    """
    Context manager yielding a transactional psycopg2 cursor.
    """
    with get_db_connection(uri) as conn:
        cursor = conn.cursor(cursor_factory=cursor_factory)
        try:
            yield cursor
        finally:
            cursor.close()
