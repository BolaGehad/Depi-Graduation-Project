"""
src/extraction: Multi-source data ingestion modules (REST API, CSV, Web Scraper).
"""

from src.extraction.base import BaseExtractor
from src.extraction.api_extractor import RestApiExtractor
from src.extraction.csv_extractor import CsvExtractor
from src.extraction.scraper_extractor import WebScraperExtractor

__all__ = [
    "BaseExtractor",
    "RestApiExtractor",
    "CsvExtractor",
    "WebScraperExtractor",
]
