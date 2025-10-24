"""Structured logging configuration using loguru."""

import sys
from pathlib import Path

from loguru import logger

from viewer.config import settings


def setup_logging() -> None:
    """Configure application logging with loguru."""
    # Remove default handler
    logger.remove()

    # Console handler with custom format
    logger.add(
        sys.stderr,
        format=settings.log_format,
        level=settings.log_level,
        colorize=True,
    )

    # File handler for production
    if settings.environment == "production":
        log_dir = settings.base_dir / "logs"
        log_dir.mkdir(exist_ok=True)

        logger.add(
            log_dir / "app_{time:YYYY-MM-DD}.log",
            rotation="00:00",  # Rotate daily at midnight
            retention="30 days",
            compression="zip",
            format=settings.log_format,
            level=settings.log_level,
        )

    logger.info(f"Logging initialized - Level: {settings.log_level}")


def get_logger(name: str):
    """Get a logger instance for a specific module.

    Args:
        name: Module name (usually __name__)

    Returns:
        Logger instance
    """
    return logger.bind(name=name)
