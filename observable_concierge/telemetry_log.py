"""Structured rotating daily file logger compatible with container stdout and ELK Filebeat shipping."""

from datetime import datetime
import logging
from pathlib import Path

TRACE_DIRECTORY = Path("traces")


def build_telemetry_logger(module_name: str) -> logging.Logger:
    """Configure daily file + stream logging once and return a module-scoped logger."""
    TRACE_DIRECTORY.mkdir(parents=True, exist_ok=True)
    daily_file = TRACE_DIRECTORY / f"agent_trace_{datetime.now().strftime('%Y-%m-%d')}.log"

    root_logger = logging.getLogger()
    if not root_logger.handlers:
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
            handlers=[
                logging.FileHandler(daily_file, encoding="utf-8"),
                logging.StreamHandler(),
            ],
        )

    scoped = logging.getLogger(module_name)
    scoped.setLevel(logging.INFO)
    return scoped
