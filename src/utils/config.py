"""
src/utils/config.py
-------------------
Central application configuration loaded from environment variables and .env file.
Uses Pydantic BaseSettings for strict type validation.
"""

from functools import lru_cache
from typing import Optional
from pydantic import Field
try:
    from pydantic_settings import BaseSettings, SettingsConfigDict
except ImportError:
    from pydantic import BaseModel as BaseSettings

    class SettingsConfigDict(dict):
        def __init__(self, **kwargs):
            super().__init__(**kwargs)


class Settings(BaseSettings):
    """Application settings with defaults and automatic environment variable resolution."""

    try:
        model_config = SettingsConfigDict(
            env_file=".env",
            env_file_encoding="utf-8",
            extra="ignore",
        )
    except Exception:
        pass

    # ------------------------------------------------------------------------
    # PostgreSQL Data Warehouse Settings
    # ------------------------------------------------------------------------
    POSTGRES_HOST: str = Field(default="postgres-warehouse", description="Database host")
    POSTGRES_PORT: int = Field(default=5432, description="Database port")
    POSTGRES_DB: str = Field(default="ecommerce_dw", description="Database name")
    POSTGRES_USER: str = Field(default="airflow", description="Database username")
    POSTGRES_PASSWORD: str = Field(default="airflow", description="Database password")
    POSTGRES_URI: Optional[str] = Field(default=None, description="Full connection URI")
    POSTGRES_LOCAL_URI: Optional[str] = Field(
        default="postgresql+psycopg2://airflow:airflow@localhost:5433/ecommerce_dw",
        description="Local connection URI for offline testing outside docker",
    )

    # ------------------------------------------------------------------------
    # Ingestion & Extractor Configurations
    # ------------------------------------------------------------------------
    API_BASE_URL: str = Field(
        default="https://fakestoreapi.com",
        description="Base URL for REST API product catalog",
    )
    API_TIMEOUT_SECONDS: int = Field(default=15, description="HTTP request timeout in seconds")
    API_MAX_RETRIES: int = Field(default=5, description="Max retries with exponential backoff")

    SCRAPER_TARGET_URL: str = Field(
        default="https://books.toscrape.com",
        description="E-commerce scraping target URL",
    )
    SCRAPER_RATE_LIMIT_DELAY: float = Field(
        default=1.0, description="Polite delay between HTTP requests in seconds"
    )

    CSV_CHUNK_SIZE: int = Field(default=10000, description="Chunk size for streaming CSV ingestion")
    CSV_CUSTOMERS_PATH: str = Field(
        default="data/raw/customers.csv", description="Path to customers CSV"
    )
    CSV_ORDERS_PATH: str = Field(default="data/raw/orders.csv", description="Path to orders CSV")

    # ------------------------------------------------------------------------
    # Pipeline SLAs & Quality Thresholds
    # ------------------------------------------------------------------------
    QUALITY_MIN_PASS_RATE: float = Field(
        default=0.95, description="Minimum acceptable quality pass rate (95%)"
    )

    @property
    def effective_db_uri(self) -> str:
        """
        Returns the resolved database connection URI.
        Checks if POSTGRES_URI is defined, otherwise builds from individual credentials.
        """
        if self.POSTGRES_URI:
            return self.POSTGRES_URI
        return (
            f"postgresql+psycopg2://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )


@lru_cache()
def get_settings() -> Settings:
    """Returns singleton cached instance of application settings."""
    return Settings()
