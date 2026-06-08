"""
Binance Futures Testnet Client Factory.

Initialises the python-binance Client configured for the USDT-M Futures
Testnet (https://testnet.binancefuture.com). API keys are loaded from a
.env file via python-dotenv — they are NEVER hardcoded.

Usage:
    from bot.client import get_client
    client = get_client()
"""

import os
import logging

from dotenv import load_dotenv
from binance.client import Client

logger = logging.getLogger("trading_bot")

# ---------------------------------------------------------------------------
# Testnet configuration
# ---------------------------------------------------------------------------
FUTURES_TESTNET_URL = "https://testnet.binancefuture.com"


def get_client() -> Client:
    """
    Create and return a python-binance Client configured for Futures Testnet.

    Loads API credentials from the .env file in the project root.
    Raises EnvironmentError if the keys are missing or still set to
    placeholder values.

    Returns:
        binance.client.Client: Authenticated client instance pointing at
                               the Futures Testnet.

    Raises:
        EnvironmentError: If BINANCE_API_KEY or BINANCE_API_SECRET is
                          missing, empty, or set to the placeholder value.
    """
    # Load .env from the project root (one level up from bot/)
    dotenv_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"
    )
    load_dotenv(dotenv_path)

    api_key = os.getenv("BINANCE_API_KEY", "").strip()
    api_secret = os.getenv("BINANCE_API_SECRET", "").strip()

    # -----------------------------------------------------------------------
    # Validate that real keys are present
    # -----------------------------------------------------------------------
    placeholder = "your_testnet_api"  # prefix used in .env.example
    if (
        not api_key
        or not api_secret
        or api_key.startswith(placeholder)
        or api_secret.startswith(placeholder)
    ):
        raise EnvironmentError(
            "\n"
            "╔══════════════════════════════════════════════════════════╗\n"
            "║  BINANCE API KEYS NOT CONFIGURED                       ║\n"
            "╠══════════════════════════════════════════════════════════╣\n"
            "║  1. Copy .env.example → .env                           ║\n"
            "║  2. Get testnet keys from:                              ║\n"
            "║     https://testnet.binancefuture.com                   ║\n"
            "║  3. Paste your API key and secret into .env             ║\n"
            "║  4. NEVER commit .env to version control                ║\n"
            "╚══════════════════════════════════════════════════════════╝\n"
        )

    # -----------------------------------------------------------------------
    # Initialise the client for Futures Testnet
    # -----------------------------------------------------------------------
    logger.debug("Initialising Binance Futures Testnet client")
    # SECURITY: Log only that we're connecting, never the actual keys
    logger.debug("API Key loaded: %s...%s", api_key[:4], api_key[-4:])

    client = Client(api_key, api_secret, testnet=True)
    client.FUTURES_URL = FUTURES_TESTNET_URL

    logger.info("Binance Futures Testnet client initialised successfully")
    return client
