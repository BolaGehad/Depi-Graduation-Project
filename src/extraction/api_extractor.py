"""
src/extraction/api_extractor.py
-------------------------------
REST API Extractor conforming to Figure 5.7 UML Class Diagram.
Ingests product catalog data from REST APIs (e.g. FakeStoreAPI)
with exponential backoff, jitter, and offline fixture fallback.
"""

import json
import os
import random
import time
from typing import Union
import pandas as pd
import requests
from requests.exceptions import RequestException

from src.extraction.base import BaseExtractor


class RestApiExtractor(BaseExtractor):
    """
    Extracts product catalog records from an external REST API.
    Implements resilient HTTP retry logic with exponential backoff and jitter.
    """

    def __init__(
        self,
        base_url: str,
        batch_id: str,
        timeout_seconds: int = 15,
        max_retries: int = 5,
    ) -> None:
        """
        Initializes the REST API extractor.

        Args:
            base_url: Root API endpoint (e.g. 'https://fakestoreapi.com')
            batch_id: Pipeline batch identifier
            timeout_seconds: Socket timeout limit per request
            max_retries: Maximum exponential backoff retry attempts
        """
        super().__init__(source_name="RestApi", batch_id=batch_id)
        self.base_url: str = base_url.rstrip("/")
        self.timeout_seconds: int = timeout_seconds
        self.max_retries: int = max_retries

    def _execute_request_with_backoff(self, endpoint: str) -> Union[dict, list]:
        """
        Executes HTTP GET request with exponential backoff and jitter.

        Args:
            endpoint: API resource path (e.g. '/products')

        Returns:
            dict or list: Parsed JSON response body

        Raises:
            RuntimeError: If all retries are exhausted and no offline fixture is available.
        """
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        headers = {
            "Accept": "application/json",
            "User-Agent": "DEPI-Ecommerce-ETL-Pipeline/1.0 (DataEngineering/Cairo)",
        }

        for attempt in range(1, self.max_retries + 1):
            try:
                self._logger.debug(
                    "Requesting URL %s (attempt %d/%d)", url, attempt, self.max_retries
                )
                response = requests.get(url, headers=headers, timeout=self.timeout_seconds)

                # If rate limited (429) or server error (5xx), trigger backoff
                if response.status_code == 429 or response.status_code >= 500:
                    wait_time = (2 ** attempt) + random.uniform(0.1, 1.0)
                    self._logger.warning(
                        "Received HTTP %d for %s. Backing off for %.2f seconds (attempt %d/%d)...",
                        response.status_code,
                        url,
                        wait_time,
                        attempt,
                        self.max_retries,
                    )
                    time.sleep(wait_time)
                    continue

                response.raise_for_status()
                return response.json()

            except (RequestException, Exception) as exc:
                wait_time = (2 ** attempt) + random.uniform(0.1, 1.0)
                self._logger.warning(
                    "Network error accessing %s: %s. Retrying in %.2f seconds (attempt %d/%d)...",
                    url,
                    exc,
                    wait_time,
                    attempt,
                    self.max_retries,
                )
                time.sleep(wait_time)

        # Fallback to local offline fixture if network is unavailable
        mock_fixture_path = os.path.join("tests", "fixtures", "mock_api_products.json")
        if not os.path.exists(mock_fixture_path):
            repo_root = os.path.dirname(
                os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            )
            mock_fixture_path = os.path.join(
                repo_root, "tests", "fixtures", "mock_api_products.json"
            )
        if os.path.exists(mock_fixture_path):
            self._logger.warning(
                "Network retries exhausted for %s. Falling back to local offline mock fixture: %s",
                url,
                mock_fixture_path,
            )
            with open(mock_fixture_path, "r", encoding="utf-8") as f:
                return json.load(f)

        raise RuntimeError(f"Failed to fetch data from {url} after {self.max_retries} retries.")

    def extract(self) -> pd.DataFrame:
        """
        Executes API extraction, normalizes JSON payloads into a DataFrame,
        and logs performance telemetry.

        Returns:
            pd.DataFrame: Product records extracted from API
        """
        self._start_time = time.time()
        self._logger.info("Initiating REST API extraction from %s/products...", self.base_url)

        raw_data = self._execute_request_with_backoff("/products")

        if isinstance(raw_data, dict) and "products" in raw_data:
            items = raw_data["products"]
        elif isinstance(raw_data, list):
            items = raw_data
        else:
            items = [raw_data]

        df = pd.DataFrame(items)

        # Unnest rating if present as dict
        if "rating" in df.columns and len(df) > 0 and isinstance(df["rating"].iloc[0], dict):
            df["rating_rate"] = df["rating"].apply(
                lambda r: r.get("rate", 0.0) if isinstance(r, dict) else 0.0
            )
            df["rating_count"] = df["rating"].apply(
                lambda r: r.get("count", 0) if isinstance(r, dict) else 0
            )
        elif "rating" in df.columns:
            df["rating_rate"] = 0.0
            df["rating_count"] = 0

        # Inject lineage metadata
        df["_batch_id"] = self.batch_id
        df["extracted_at"] = pd.Timestamp.utcnow()

        self.log_extraction_metrics(len(df))
        return df
