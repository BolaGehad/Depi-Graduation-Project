"""
tests/test_extraction.py
-------------------------
Unit tests verifying BaseExtractor, RestApiExtractor, CsvExtractor, and WebScraperExtractor.
"""

from unittest.mock import MagicMock, patch
import pandas as pd
import pytest

from src.extraction.base import BaseExtractor
from src.extraction.api_extractor import RestApiExtractor
from src.extraction.csv_extractor import CsvExtractor
from src.extraction.scraper_extractor import WebScraperExtractor


class ConcreteExtractor(BaseExtractor):
    def extract(self) -> pd.DataFrame:
        self._start_time = 100.0
        df = pd.DataFrame([{"id": 1, "name": "test"}])
        self.log_extraction_metrics(len(df))
        return df


def test_base_extractor_attributes_and_logging():
    ext = ConcreteExtractor(source_name="MockSource", batch_id="BATCH_123")
    assert ext.source_name == "MockSource"
    assert ext.batch_id == "BATCH_123"
    df = ext.extract()
    assert len(df) == 1


def test_api_extractor_with_mock_fixture():
    ext = RestApiExtractor(
        base_url="https://fakestoreapi.com",
        batch_id="BATCH_API_TEST",
        timeout_seconds=5,
        max_retries=1,
    )

    # Force fallback to offline mock fixture
    with patch("requests.get", side_effect=Exception("Simulated network timeout")):
        df = ext.extract()
        assert not df.empty
        assert "title" in df.columns
        assert "price" in df.columns
        assert "_batch_id" in df.columns
        assert df["_batch_id"].iloc[0] == "BATCH_API_TEST"


def test_csv_extractor_batch_and_chunks(tmp_path):
    csv_file = tmp_path / "test_orders.csv"
    csv_file.write_text(
        "order_id,customer_id,unit_price\n"
        "ORD-1,CUST-1,100\n"
        "ORD-2,CUST-2,200\n"
        "ORD-3,CUST-3,300\n"
    )

    ext = CsvExtractor(file_path=str(csv_file), chunk_size=2, batch_id="BATCH_CSV_TEST")

    # Test full extract
    df_full = ext.extract()
    assert len(df_full) == 3
    assert "source_filename" in df_full.columns

    # Test streaming chunks
    chunks = list(ext.extract_chunks())
    assert len(chunks) == 2
    assert len(chunks[0]) == 2
    assert len(chunks[1]) == 1


def test_csv_extractor_file_not_found():
    ext = CsvExtractor(file_path="/invalid/nonexistent.csv", batch_id="BATCH_ERR")
    with pytest.raises(FileNotFoundError):
        ext.extract()


def test_scraper_extractor_html_parsing():
    html_sample = """
    <html>
        <body>
            <article class="product_pod">
                <h3><a title="A Light in the Attic">A Light in the ...</a></h3>
                <p class="price_color">£51.77</p>
                <p class="availability">In stock</p>
            </article>
            <article class="product_pod">
                <h3><a title="Tipping the Velvet">Tipping the Velvet</a></h3>
                <p class="price_color">£53.74</p>
                <p class="availability">In stock</p>
            </article>
        </body>
    </html>
    """
    ext = WebScraperExtractor(
        target_url="https://books.toscrape.com",
        batch_id="BATCH_SCRAPE_TEST",
        rate_limit_delay=0.0,
    )

    parsed = ext._parse_html_catalog(html_sample)
    assert len(parsed) == 2
    assert parsed[0]["raw_title"] == "A Light in the Attic"
    assert parsed[0]["raw_price_text"] == "£51.77"


def test_scraper_extractor_offline_fallback():
    ext = WebScraperExtractor(
        target_url="https://books.toscrape.com",
        batch_id="BATCH_SCRAPE_OFFLINE",
        rate_limit_delay=0.0,
    )
    with patch("requests.get", side_effect=Exception("Offline simulated error")):
        df = ext.extract()
        assert not df.empty
        assert "raw_title" in df.columns
        assert df["_batch_id"].iloc[0] == "BATCH_SCRAPE_OFFLINE"


def test_api_extractor_http_429_and_dict_payload():
    ext = RestApiExtractor(
        base_url="https://fakestoreapi.com",
        batch_id="BATCH_429",
        timeout_seconds=1,
        max_retries=2,
    )
    resp_429 = MagicMock()
    resp_429.status_code = 429

    resp_200 = MagicMock()
    resp_200.status_code = 200
    resp_200.json.return_value = {
        "products": [
            {
                "id": 1,
                "title": "Widget",
                "price": 12.5,
                "category": "electronics",
                "rating": {"rate": 4.5, "count": 10},
            }
        ]
    }
    with patch("requests.get", side_effect=[resp_429, resp_200]), patch("time.sleep"):
        df = ext.extract()
        assert len(df) == 1
        assert df["rating_rate"].iloc[0] == 4.5
        assert df["rating_count"].iloc[0] == 10


def test_scraper_extractor_empty_html():
    ext = WebScraperExtractor(
        target_url="https://books.toscrape.com",
        batch_id="BATCH_EMPTY",
        rate_limit_delay=0.0,
    )
    assert ext._parse_html_catalog("<html><body><p>No products</p></body></html>") == []
