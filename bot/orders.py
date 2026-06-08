"""
Order Execution Layer for Binance Futures Testnet.

Provides three order functions that wrap the python-binance Futures API:
  - place_market_order()     → Immediate execution at best price
  - place_limit_order()      → Rests on order book at specified price (GTC)
  - place_stop_limit_order() → Triggered at stop_price, executes at limit price

Each function follows the same pattern:
  1. Log the request payload (DEBUG)
  2. Call the Binance Futures API
  3. Log the raw response (DEBUG)
  4. Log success summary (INFO)
  5. Return a standardised result dict

API keys are NEVER logged — only masked fragments appear in debug output.
"""

import logging
import re

from binance.client import Client
from binance.enums import (
    ORDER_TYPE_MARKET,
    ORDER_TYPE_LIMIT,
    FUTURE_ORDER_TYPE_STOP,
    TIME_IN_FORCE_GTC,
)
from binance.exceptions import BinanceAPIException, BinanceOrderException

logger = logging.getLogger("trading_bot")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _redact_keys(payload: dict) -> dict:
    """
    Return a copy of the payload with any API key / secret values redacted.

    Scans all string values for patterns that look like API credentials and
    replaces them with '***REDACTED***'.
    """
    redacted = {}
    sensitive_keys = {"api_key", "apikey", "secret", "api_secret", "signature"}
    for k, v in payload.items():
        if k.lower() in sensitive_keys:
            redacted[k] = "***REDACTED***"
        elif isinstance(v, str) and len(v) > 20:
            # Extra safety: redact long strings that look like keys
            if re.match(r'^[A-Za-z0-9]{30,}$', v):
                redacted[k] = "***REDACTED***"
            else:
                redacted[k] = v
        else:
            redacted[k] = v
    return redacted


def _build_result(response: dict) -> dict:
    """
    Extract a standardised result dict from a raw Binance API response.

    Handles both standard order responses (orderId, status) and conditional/
    algo order responses (algoId, algoStatus) used by STOP orders on Futures.

    Returns:
        dict with keys: orderId, status, executedQty, avgPrice, symbol, side, type
    """
    return {
        "orderId": response.get("orderId") or response.get("algoId"),
        "status": response.get("status") or response.get("algoStatus"),
        "executedQty": response.get("executedQty", response.get("quantity", "0")),
        "avgPrice": response.get("avgPrice", "0"),
        "symbol": response.get("symbol"),
        "side": response.get("side"),
        "type": response.get("type") or response.get("orderType"),
    }


# ---------------------------------------------------------------------------
# Order Functions
# ---------------------------------------------------------------------------

def place_market_order(client: Client, symbol: str, side: str, quantity: float) -> dict:
    """
    Place a MARKET order on Binance Futures Testnet.

    Executes immediately at the best available price. No price parameter needed.

    Args:
        client:   Authenticated Binance Client (testnet).
        symbol:   Trading pair (e.g. 'BTCUSDT').
        side:     'BUY' or 'SELL'.
        quantity: Order quantity (e.g. 0.01).

    Returns:
        dict: Standardised result with orderId, status, executedQty, avgPrice.

    Raises:
        BinanceAPIException: On API-level errors (invalid symbol, insufficient balance).
        BinanceOrderException: On order-specific errors.
    """
    request_payload = {
        "symbol": symbol,
        "side": side,
        "type": "MARKET",
        "quantity": quantity,
    }

    logger.debug("[REQUEST] MARKET order — %s", _redact_keys(request_payload))

    response = client.futures_create_order(
        symbol=symbol,
        side=side,
        type=ORDER_TYPE_MARKET,
        quantity=quantity,
    )

    logger.debug("[RESPONSE] Raw API response — %s", _redact_keys(response))

    result = _build_result(response)
    logger.info(
        "[SUCCESS] MARKET %s %s %s — orderId=%s, status=%s",
        side, quantity, symbol, result["orderId"], result["status"],
    )

    return result


def place_limit_order(
    client: Client, symbol: str, side: str, quantity: float, price: float
) -> dict:
    """
    Place a LIMIT order on Binance Futures Testnet.

    Rests on the order book at the specified price until filled or cancelled.
    Uses timeInForce=GTC (Good Till Cancelled).

    Args:
        client:   Authenticated Binance Client (testnet).
        symbol:   Trading pair (e.g. 'ETHUSDT').
        side:     'BUY' or 'SELL'.
        quantity: Order quantity (e.g. 0.1).
        price:    Limit price (e.g. 3500.00).

    Returns:
        dict: Standardised result with orderId, status, executedQty, avgPrice.

    Raises:
        BinanceAPIException: On API-level errors.
        BinanceOrderException: On order-specific errors.
    """
    request_payload = {
        "symbol": symbol,
        "side": side,
        "type": "LIMIT",
        "quantity": quantity,
        "price": price,
        "timeInForce": "GTC",
    }

    logger.debug("[REQUEST] LIMIT order — %s", _redact_keys(request_payload))

    response = client.futures_create_order(
        symbol=symbol,
        side=side,
        type=ORDER_TYPE_LIMIT,
        quantity=quantity,
        price=str(price),
        timeInForce=TIME_IN_FORCE_GTC,
    )

    logger.debug("[RESPONSE] Raw API response — %s", _redact_keys(response))

    result = _build_result(response)
    logger.info(
        "[SUCCESS] LIMIT %s %s %s @ %s — orderId=%s, status=%s",
        side, quantity, symbol, price, result["orderId"], result["status"],
    )

    return result


def place_stop_limit_order(
    client: Client,
    symbol: str,
    side: str,
    quantity: float,
    price: float,
    stop_price: float,
) -> dict:
    """
    Place a STOP_LIMIT order on Binance Futures Testnet.

    The order is triggered when the market price reaches stop_price, then
    executes as a limit order at the specified price. Uses timeInForce=GTC.

    On Binance Futures, this maps to type=STOP (not STOP_LIMIT, which is
    the Spot API name).

    Args:
        client:     Authenticated Binance Client (testnet).
        symbol:     Trading pair (e.g. 'BTCUSDT').
        side:       'BUY' or 'SELL'.
        quantity:   Order quantity (e.g. 0.01).
        price:      Limit execution price (e.g. 67000).
        stop_price: Trigger price (e.g. 66500).

    Returns:
        dict: Standardised result with orderId, status, executedQty, avgPrice.

    Raises:
        BinanceAPIException: On API-level errors.
        BinanceOrderException: On order-specific errors.
    """
    request_payload = {
        "symbol": symbol,
        "side": side,
        "type": "STOP (STOP_LIMIT)",
        "quantity": quantity,
        "price": price,
        "stopPrice": stop_price,
        "timeInForce": "GTC",
    }

    logger.debug("[REQUEST] STOP_LIMIT order — %s", _redact_keys(request_payload))

    response = client.futures_create_order(
        symbol=symbol,
        side=side,
        type=FUTURE_ORDER_TYPE_STOP,
        quantity=quantity,
        price=str(price),
        stopPrice=str(stop_price),
        timeInForce=TIME_IN_FORCE_GTC,
    )

    logger.debug("[RESPONSE] Raw API response — %s", _redact_keys(response))

    result = _build_result(response)
    logger.info(
        "[SUCCESS] STOP_LIMIT %s %s %s @ %s (trigger: %s) — orderId=%s, status=%s",
        side, quantity, symbol, price, stop_price,
        result["orderId"], result["status"],
    )

    return result
