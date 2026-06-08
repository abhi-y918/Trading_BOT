#!/usr/bin/env python3
"""
CLI Entry Point — Binance Futures Testnet Trading Bot.

Parses command-line arguments with argparse, validates all inputs, then places
orders via the bot.orders layer. Outputs a formatted order summary and result
table with coloured success/failure indicators.

Usage:
    python cli.py place-order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
    python cli.py place-order --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.1 --price 3500
    python cli.py place-order --symbol BTCUSDT --side BUY --type STOP_LIMIT --quantity 0.01 --price 67000 --stop-price 66500
"""

import sys
import argparse
import logging
import io

from colorama import init as colorama_init, Fore, Style

from bot.logging_config import setup_logging
from bot.client import get_client
from bot.validators import (
    validate_symbol,
    validate_side,
    validate_order_type,
    validate_quantity,
    validate_price,
    validate_stop_price,
)
from bot.orders import (
    place_market_order,
    place_limit_order,
    place_stop_limit_order,
)

# Binance SDK exceptions
from binance.exceptions import BinanceAPIException, BinanceOrderException

# requests exceptions (python-binance uses requests internally)
import requests.exceptions


# ---------------------------------------------------------------------------
# CLI Output Helpers
# ---------------------------------------------------------------------------

def print_order_request(symbol: str, side: str, order_type: str, quantity: float,
                        price: float = None, stop_price: float = None) -> None:
    """Print a formatted order request summary before placing the order."""
    print(f"\n{'─' * 40}")
    print(f"{'--- Order Request ---':^40}")
    print(f"{'─' * 40}")
    print(f"  Symbol   : {symbol}")
    print(f"  Side     : {side}")
    print(f"  Type     : {order_type}")
    print(f"  Quantity : {quantity}")
    if price is not None:
        print(f"  Price    : {price}")
    if stop_price is not None:
        print(f"  Stop Price: {stop_price}")
    print(f"{'─' * 40}\n")


def print_order_response(result: dict) -> None:
    """Print a formatted order response table after the order is placed."""
    print(f"\n{'─' * 40}")
    print(f"{'--- Order Response ---':^40}")
    print(f"{'─' * 40}")
    print(f"  Order ID     : {result.get('orderId', 'N/A')}")
    print(f"  Status       : {result.get('status', 'N/A')}")
    print(f"  Executed Qty : {result.get('executedQty', 'N/A')}")
    print(f"  Avg Price    : {result.get('avgPrice', 'N/A')}")
    print(f"{'─' * 40}\n")


def print_success(message: str) -> None:
    """Print a green success message with a checkmark."""
    print(f"{Fore.GREEN}{Style.BRIGHT}[OK] {message}{Style.RESET_ALL}")


def print_error(message: str) -> None:
    """Print a red error message with an X mark."""
    print(f"{Fore.RED}{Style.BRIGHT}[X] {message}{Style.RESET_ALL}")


def print_warning(message: str) -> None:
    """Print a yellow warning message."""
    print(f"{Fore.YELLOW}{Style.BRIGHT}[!] {message}{Style.RESET_ALL}")


# ---------------------------------------------------------------------------
# Argument Parser
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    """Build and return the argparse argument parser with the place-order subcommand."""
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Binance Futures Testnet Trading Bot — Place orders via CLI",
        epilog=(
            "Examples:\n"
            "  python cli.py place-order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01\n"
            "  python cli.py place-order --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.1 --price 3500\n"
            "  python cli.py place-order --symbol BTCUSDT --side BUY --type STOP_LIMIT "
            "--quantity 0.01 --price 67000 --stop-price 66500\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # ── place-order subcommand ──
    order_parser = subparsers.add_parser(
        "place-order",
        help="Place an order on Binance Futures Testnet",
        description="Place a MARKET, LIMIT, or STOP_LIMIT order.",
    )

    order_parser.add_argument(
        "--symbol", required=True,
        help="Trading pair symbol (e.g. BTCUSDT, ETHUSDT)",
    )
    order_parser.add_argument(
        "--side", required=True,
        help="Order side: BUY or SELL",
    )
    order_parser.add_argument(
        "--type", required=True, dest="order_type",
        help="Order type: MARKET, LIMIT, or STOP_LIMIT",
    )
    order_parser.add_argument(
        "--quantity", required=True, type=float,
        help="Order quantity (e.g. 0.01)",
    )
    order_parser.add_argument(
        "--price", type=float, default=None,
        help="Limit price (required for LIMIT and STOP_LIMIT orders)",
    )
    order_parser.add_argument(
        "--stop-price", type=float, default=None,
        help="Stop/trigger price (required for STOP_LIMIT orders)",
    )

    return parser


# ---------------------------------------------------------------------------
# Main Entry Point
# ---------------------------------------------------------------------------

def main() -> None:
    """Main CLI entry point."""
    # Reconfigure stdout to UTF-8 to avoid encoding issues on Windows
    if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
        sys.stdout = io.TextIOWrapper(
            sys.stdout.buffer, encoding="utf-8", errors="replace"
        )
        sys.stderr = io.TextIOWrapper(
            sys.stderr.buffer, encoding="utf-8", errors="replace"
        )

    # Initialise colorama for Windows ANSI support
    colorama_init(autoreset=False)

    # Set up logging before anything else
    logger = setup_logging()

    # Parse arguments
    parser = build_parser()
    args = parser.parse_args()

    # If no command given, print help and exit
    if not args.command:
        parser.print_help()
        sys.exit(1)

    # ── Handle place-order ──
    if args.command == "place-order":
        _handle_place_order(args, logger)


def _handle_place_order(args: argparse.Namespace, logger: logging.Logger) -> None:
    """Handle the place-order subcommand."""

    # ──────────────────────────────────────────────────────────────────────
    # Step 1: Validate all inputs
    # ──────────────────────────────────────────────────────────────────────
    try:
        symbol = validate_symbol(args.symbol)
        side = validate_side(args.side)
        order_type = validate_order_type(args.order_type)
        quantity = validate_quantity(args.quantity)
        price = validate_price(args.price, order_type)
        stop_price = validate_stop_price(args.stop_price, order_type, price)
    except ValueError as e:
        print_error(f"Validation Error: {e}")
        logger.error("[VALIDATION] %s", e)
        sys.exit(1)

    # ──────────────────────────────────────────────────────────────────────
    # Step 2: Print order summary BEFORE placing
    # ──────────────────────────────────────────────────────────────────────
    print_order_request(symbol, side, order_type, quantity, price, stop_price)

    # ──────────────────────────────────────────────────────────────────────
    # Step 3: Initialise client
    # ──────────────────────────────────────────────────────────────────────
    try:
        client = get_client()
    except EnvironmentError as e:
        print_error(f"Configuration Error: {e}")
        logger.error("[CONFIG] %s", e)
        sys.exit(1)

    # ──────────────────────────────────────────────────────────────────────
    # Step 4: Place the order
    # ──────────────────────────────────────────────────────────────────────
    try:
        if order_type == "MARKET":
            result = place_market_order(client, symbol, side, quantity)

        elif order_type == "LIMIT":
            result = place_limit_order(client, symbol, side, quantity, price)

        elif order_type == "STOP_LIMIT":
            result = place_stop_limit_order(
                client, symbol, side, quantity, price, stop_price
            )

        # ── Step 5: Print result ──
        print_order_response(result)
        print_success("Order placed successfully")

    # ──────────────────────────────────────────────────────────────────────
    # Error handling — catch all known exception types
    # ──────────────────────────────────────────────────────────────────────
    except BinanceAPIException as e:
        error_msg = f"Binance API Error [{e.code}]: {e.message}"
        print_error(error_msg)
        logger.error("[API ERROR] code=%s, message=%s", e.code, e.message, exc_info=True)
        sys.exit(2)

    except BinanceOrderException as e:
        error_msg = f"Order Error [{e.code}]: {e.message}"
        print_error(error_msg)
        logger.error("[ORDER ERROR] code=%s, message=%s", e.code, e.message, exc_info=True)
        sys.exit(2)

    except requests.exceptions.ConnectionError:
        error_msg = "Network error — check your internet connection and try again."
        print_error(error_msg)
        logger.error("[NETWORK] Connection error — unable to reach Binance API", exc_info=True)
        sys.exit(2)

    except requests.exceptions.Timeout:
        error_msg = "Network error — request timed out. Please try again."
        print_error(error_msg)
        logger.error("[NETWORK] Request timed out", exc_info=True)
        sys.exit(2)

    except Exception as e:
        error_msg = f"Unexpected error: {e}"
        print_error(error_msg)
        logger.error("[UNEXPECTED] %s", e, exc_info=True)
        sys.exit(2)


if __name__ == "__main__":
    main()
