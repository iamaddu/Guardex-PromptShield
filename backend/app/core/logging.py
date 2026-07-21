"""
Application-wide structured logging setup.

Kept intentionally simple (stdlib `logging` with a consistent
formatter) so it has zero extra dependencies, but structured enough
(timestamp, level, logger name, request-relevant context) to be a
solid foundation for later additions like request-ID correlation.
"""

import logging
import sys

from app.core.config import get_settings

_LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def configure_logging() -> None:
    """Configure the root logger once, at application startup."""
    settings = get_settings()

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter(fmt=_LOG_FORMAT, datefmt=_DATE_FORMAT))

    root_logger = logging.getLogger()
    root_logger.setLevel(settings.LOG_LEVEL)

    # Avoid duplicate handlers if configure_logging() is called more
    # than once (e.g. under the test runner + app import).
    root_logger.handlers.clear()
    root_logger.addHandler(handler)

    # Quiet down noisy third-party loggers unless we're in DEBUG mode.
    if settings.LOG_LEVEL != "DEBUG":
        logging.getLogger("uvicorn.access").setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    """Convenience accessor so modules don't need to import logging directly."""
    return logging.getLogger(name)
