"""
src/extraction/csv_extractor.py
-------------------------------
Flat File CSV Extractor conforming to Figure 5.7 UML Class Diagram.
Utilizes chunked streaming generators (chunksize=10,000) for low-memory footprint.
"""

import os
import time
from typing import Generator
import pandas as pd

from src.extraction.base import BaseExtractor


class CsvExtractor(BaseExtractor):
    """
    Extracts customer and order transactions from flat CSV files.
    Supports both batch extraction and memory-efficient streaming chunk generation.
    """

    def __init__(self, file_path: str, chunk_size: int = 10000, batch_id: str = "") -> None:
        """
        Initializes the CSV extractor.

        Args:
            file_path: Path to target CSV file on local filesystem
            chunk_size: Number of records to read per chunk in streaming mode
            batch_id: Pipeline batch identifier
        """
        super().__init__(source_name="CsvExtractor", batch_id=batch_id)
        self.file_path: str = file_path
        self.chunk_size: int = chunk_size

    def extract_chunks(self) -> Generator[pd.DataFrame, None, None]:
        """
        Streams records in chunks to prevent high memory consumption on large files.

        Yields:
            pd.DataFrame: Sliced batch of records
        """
        if not os.path.exists(self.file_path):
            raise FileNotFoundError(f"Source file not found at path: {self.file_path}")

        self._start_time = time.time()
        self._logger.info(
            "Streaming CSV chunks (chunksize=%d) from %s...",
            self.chunk_size,
            self.file_path,
        )

        total_rows = 0
        reader = pd.read_csv(
            self.file_path,
            chunksize=self.chunk_size,
            dtype=str,
            keep_default_na=False,
            encoding="utf-8",
        )

        filename = os.path.basename(self.file_path)
        for chunk_df in reader:
            chunk_df["source_filename"] = filename
            chunk_df["_batch_id"] = self.batch_id
            chunk_df["extracted_at"] = pd.Timestamp.utcnow()
            total_rows += len(chunk_df)
            yield chunk_df

        self.log_extraction_metrics(total_rows)

    def extract(self) -> pd.DataFrame:
        """
        Extracts the entire CSV into a single DataFrame.

        Returns:
            pd.DataFrame: Ingested table
        """
        if not os.path.exists(self.file_path):
            raise FileNotFoundError(f"Source file not found at path: {self.file_path}")

        self._start_time = time.time()
        self._logger.info("Reading full CSV dataset from %s...", self.file_path)

        df = pd.read_csv(
            self.file_path,
            dtype=str,
            keep_default_na=False,
            encoding="utf-8",
        )
        df["source_filename"] = os.path.basename(self.file_path)
        df["_batch_id"] = self.batch_id
        df["extracted_at"] = pd.Timestamp.utcnow()

        self.log_extraction_metrics(len(df))
        return df
