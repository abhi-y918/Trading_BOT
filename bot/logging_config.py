"""
Logging Configuration for Binance Futures Testnet Trading Bot.

Sets up dual-handler logging:
  - RotatingFileHandler → logs/trading_bot.log (DEBUG level, 5MB, 3 backups)
  - StreamHandler       → console (INFO level)

Log format: [TIMESTAMP] [LEVEL] [MODULE] — message

Suppresses noisy third-party loggers (urllib3, binance, requests).
Never logs API keys or secrets.
"""

import os
import logging
from logging.handlers import RotatingFileHandler


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs")
LOG_FILE = os.path.join(LOG_DIR, "trading_bot.log")
LOG_FORMAT = "[%(asctime)s] [%(levelname)s] [%(module)s] — %(message)s"
LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
MAX_BYTES = 5 * 1024 * 1024  # 5 MB
BACKUP_COUNT = 3

# Third-party loggers to suppress
NOISY_LOGGERS = ["urllib3", "binance", "requests", "chardet", "charset_normalizer"]


def setup_logging() -> logging.Logger:
    """
    Configure and return the application-wide logger.

    Returns:
        logging.Logger: The configured 'trading_bot' logger instance.
    """
    # Ensure log directory exists
    os.makedirs(LOG_DIR, exist_ok=True)

    # Create the main application logger
    logger = logging.getLogger("trading_bot")
    logger.setLevel(logging.DEBUG)  # Capture everything; handlers filter by level

    # Prevent duplicate handlers if setup_logging() is called multiple times
    if logger.handlers:
        return logger

    # Formatter
    formatter = logging.Formatter(LOG_FORMAT, datefmt=LOG_DATE_FORMAT)

    # -----------------------------------------------------------------------
    # Handler 1: RotatingFileHandler → logs/trading_bot.log
    # Captures DEBUG and above — includes raw API payloads for debugging
    # -----------------------------------------------------------------------
    file_handler = RotatingFileHandler(
        LOG_FILE,
        maxBytes=MAX_BYTES,
        backupCount=BACKUP_COUNT,
        encoding="utf-8",
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    # -----------------------------------------------------------------------
    # Handler 2: StreamHandler → console (stdout)
    # Captures INFO and above — only user-relevant messages
    # -----------------------------------------------------------------------
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # -----------------------------------------------------------------------
    # Suppress noisy third-party loggers
    # -----------------------------------------------------------------------
    for lib_logger_name in NOISY_LOGGERS:
        logging.getLogger(lib_logger_name).setLevel(logging.WARNING)

    logger.debug("Logging initialised — file: %s, console: INFO", LOG_FILE)
    return logger
