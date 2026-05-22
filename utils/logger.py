"""
GestureDeck AI - Logger Utility
Logging terpusat untuk seluruh sistem.
"""

import logging
import os
from datetime import datetime


def setup_logger(name="gesturedeck", level=logging.INFO):
    """
    Setup logger dengan format konsisten.

    Args:
        name: Nama logger.
        level: Level logging.

    Returns:
        Logger instance.
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)

    # Hindari duplicate handler
    if logger.handlers:
        return logger

    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)

    # Format
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-7s | %(name)-15s | %(message)s",
        datefmt="%H:%M:%S",
    )
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    return logger


# Pre-configured loggers
app_logger = setup_logger("gesturedeck.app")
vision_logger = setup_logger("gesturedeck.vision")
engine_logger = setup_logger("gesturedeck.engine")
