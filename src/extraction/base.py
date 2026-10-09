"""
src/extraction/base.py
----------------------
Abstract BaseExtractor definition conforming to Figure 5.7 UML Class Diagram.
Enforces standard telemetry, row counting, and execution timing across all extractors.
"""

from abc import ABC, abstractmethod
import time
from typing import Optional
import pandas as pd

from src.utils.logger import get_logger


class BaseExtractor(ABC):
    """
    Abstract base class for all data ingestion extractors.
    Tracks source metadata, batch lineage, and logs performance metrics.
    """

    def __init__(self, source_name: str, batch_id: str) -> None:
        """
        Initializes base extractor attributes.

        Args:
            source_name: Descriptive name of the source (e.g. 'FakeStoreAPI', 'CustomerOrdersCSV')
            batch_id: Airflow run ID or unique batch execution identifier
        """
        self.source_name: str = source_name
        self.batch_id: str = batch_id
        self._logger = get_logger(f"extractor.{source_name.lower()}")
        self._start_time: Optional[float] = None

    @abstractmethod
    def extract(self) -> pd.DataFrame:
        """
        Executes ingestion from the target source and returns a pandas DataFrame.

        Returns:
            pd.DataFrame: Ingested raw dataset
        """
        pass

    def log_extraction_metrics(self, row_count: int) -> None:
        """
        Logs duration and record count upon extraction completion.

        Args:
            row_count: Number of records successfully extracted
        """
        duration = 0.0
        if self._start_time is not None:
            duration = round(time.time() - self._start_time, 2)
        self._logger.info(
            "Extraction completed for source '%s' (Batch: %s): %d records extracted in %.2f seconds.",
            self.source_name,
            self.batch_id,
            row_count,
            duration,
        )
