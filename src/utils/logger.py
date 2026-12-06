"""
src/utils/logger.py
-------------------
Centralized, structured colored logging utility for the DEPI Capstone Pipeline.
Provides uniform formatting across CLI, tests, Airflow operators, and background workers.
"""

import logging
import os
import sys
from typing import Optional

try:
    import colorlog

    COLORLOG_AVAILABLE = True
except ImportError:
    COLORLOG_AVAILABLE = False


def get_logger(name: str = "ecommerce_etl", log_level: Optional[str] = None) -> logging.Logger:
    """
    Creates or retrieves a standardized logger with color formatting for stdout
    and structured ISO timestamp formatting.

    Args:
        name: Name of the logger module / component.
        log_level: Optional log level override ('DEBUG', 'INFO', 'WARNING', 'ERROR').

    Returns:
        Configured logging.Logger instance.
    """
    logger = logging.getLogger(name)

    # Resolve log level from argument or environment
    resolved_level_name = (
        log_level or os.getenv("LOG_LEVEL", "INFO")
    ).upper()
    resolved_level = getattr(logging, resolved_level_name, logging.INFO)
    logger.setLevel(resolved_level)

    if logger.handlers:
        return logger

    class _DynamicStdoutHandler(logging.StreamHandler):
        """StreamHandler that always emits to the current sys.stdout (e.g. Airflow/pytest)."""

        def __init__(self) -> None:
            super().__init__(sys.stdout)

        @property
        def stream(self):
            return sys.stdout

        @stream.setter
        def stream(self, _value):
            pass

    handler = _DynamicStdoutHandler()
    handler.setLevel(resolved_level)

    date_format = "%Y-%m-%d %H:%M:%S"

    if COLORLOG_AVAILABLE and sys.stdout.isatty():
        formatter = colorlog.ColoredFormatter(
            "%(log_color)s%(asctime)s | %(levelname)-8s | [%(name)s] %(message)s",
            datefmt=date_format,
            log_colors={
                "DEBUG": "cyan",
                "INFO": "green",
                "WARNING": "yellow",
                "ERROR": "red",
                "CRITICAL": "bold_red",
            },
        )
    else:
        formatter = logging.Formatter(
            fmt="%(asctime)s | %(levelname)-8s | [%(name)s] %(message)s",
            datefmt=date_format,
        )

    handler.setFormatter(formatter)
    logger.addHandler(handler)
    logger.propagate = False

    return logger
