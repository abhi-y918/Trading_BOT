"""
Input Validators for the Trading Bot CLI.

Each validator function:
  - Accepts raw user input (typically a string)
  - Returns the cleaned / normalised value on success
  - Raises ValueError with a clear, human-readable message on failure

These are pure functions with no side effects — they do not call the API,
log, or modify any external state.
"""


def validate_symbol(symbol: str) -> str:
    """
    Validate and normalise a trading symbol.

    Rules:
      - Must be a non-empty string
      - Must contain only alphanumeric characters (e.g. BTCUSDT, ETHUSDT)
      - Normalised to uppercase

    Args:
        symbol: Raw symbol string from user input.

    Returns:
        str: Uppercase, validated symbol.

    Raises:
        ValueError: If symbol is empty or contains non-alphanumeric characters.
    """
    if not symbol or not isinstance(symbol, str):
        raise ValueError(
            "Symbol is required. "
            "Provide a valid trading pair (e.g. BTCUSDT, ETHUSDT)."
        )

    symbol = symbol.strip().upper()

    if not symbol:
        raise ValueError(
            "Symbol cannot be empty or whitespace. "
            "Provide a valid trading pair (e.g. BTCUSDT, ETHUSDT)."
        )

    if not symbol.isalnum():
        raise ValueError(
            f"Symbol '{symbol}' contains invalid characters. "
            "Only alphanumeric characters are allowed (e.g. BTCUSDT)."
        )

    return symbol


def validate_side(side: str) -> str:
    """
    Validate and normalise the order side.

    Rules:
      - Must be 'BUY' or 'SELL' (case-insensitive)
      - Normalised to uppercase

    Args:
        side: Raw side string from user input.

    Returns:
        str: 'BUY' or 'SELL'.

    Raises:
        ValueError: If side is not BUY or SELL.
    """
    if not side or not isinstance(side, str):
        raise ValueError("Order side is required. Must be BUY or SELL.")

    side = side.strip().upper()
    valid_sides = ("BUY", "SELL")

    if side not in valid_sides:
        raise ValueError(
            f"Invalid side '{side}'. Must be one of: {', '.join(valid_sides)}."
        )

    return side


def validate_order_type(order_type: str) -> str:
    """
    Validate and normalise the order type.

    Rules:
      - Must be 'MARKET', 'LIMIT', or 'STOP_LIMIT' (case-insensitive)
      - Normalised to uppercase

    Args:
        order_type: Raw order type string from user input.

    Returns:
        str: 'MARKET', 'LIMIT', or 'STOP_LIMIT'.

    Raises:
        ValueError: If order_type is not one of the accepted values.
    """
    if not order_type or not isinstance(order_type, str):
        raise ValueError(
            "Order type is required. Must be MARKET, LIMIT, or STOP_LIMIT."
        )

    order_type = order_type.strip().upper()
    valid_types = ("MARKET", "LIMIT", "STOP_LIMIT")

    if order_type not in valid_types:
        raise ValueError(
            f"Invalid order type '{order_type}'. "
            f"Must be one of: {', '.join(valid_types)}."
        )

    return order_type


def validate_quantity(quantity) -> float:
    """
    Validate order quantity.

    Rules:
      - Must be convertible to a positive float
      - Zero and negative values are rejected

    Args:
        quantity: Raw quantity value (string or numeric).

    Returns:
        float: Validated positive quantity.

    Raises:
        ValueError: If quantity is not a valid positive number.
    """
    try:
        qty = float(quantity)
    except (TypeError, ValueError):
        raise ValueError(
            f"Invalid quantity '{quantity}'. Must be a positive number (e.g. 0.01)."
        )

    if qty <= 0:
        raise ValueError(
            f"Quantity must be positive, got {qty}. "
            "Provide a value greater than 0 (e.g. 0.01)."
        )

    return qty


def validate_price(price, order_type: str) -> float | None:
    """
    Validate order price based on order type.

    Rules:
      - Required and must be positive for LIMIT and STOP_LIMIT orders
      - Ignored (returns None) for MARKET orders

    Args:
        price: Raw price value (string, numeric, or None).
        order_type: Validated order type ('MARKET', 'LIMIT', 'STOP_LIMIT').

    Returns:
        float | None: Validated positive price, or None for MARKET orders.

    Raises:
        ValueError: If price is missing/invalid for LIMIT or STOP_LIMIT orders.
    """
    requires_price = order_type in ("LIMIT", "STOP_LIMIT")

    if not requires_price:
        return None  # MARKET orders don't use a price

    if price is None:
        raise ValueError(
            f"Price is required for {order_type} orders. "
            "Use --price to specify the limit price."
        )

    try:
        p = float(price)
    except (TypeError, ValueError):
        raise ValueError(
            f"Invalid price '{price}'. Must be a positive number."
        )

    if p <= 0:
        raise ValueError(
            f"Price must be positive, got {p}. "
            "Provide a value greater than 0."
        )

    return p


def validate_stop_price(stop_price, order_type: str, price=None) -> float | None:
    """
    Validate stop price based on order type.

    Rules:
      - Required and must be positive for STOP_LIMIT orders only
      - Must differ from the limit price (they serve different purposes)
      - Ignored (returns None) for MARKET and LIMIT orders

    Args:
        stop_price: Raw stop price value (string, numeric, or None).
        order_type: Validated order type ('MARKET', 'LIMIT', 'STOP_LIMIT').
        price: The validated limit price (for comparison check).

    Returns:
        float | None: Validated positive stop price, or None if not applicable.

    Raises:
        ValueError: If stop price is missing, invalid, or equal to limit price
                     for STOP_LIMIT orders.
    """
    if order_type != "STOP_LIMIT":
        return None  # Only STOP_LIMIT orders use a stop price

    if stop_price is None:
        raise ValueError(
            "Stop price is required for STOP_LIMIT orders. "
            "Use --stop-price to specify the trigger price."
        )

    try:
        sp = float(stop_price)
    except (TypeError, ValueError):
        raise ValueError(
            f"Invalid stop price '{stop_price}'. Must be a positive number."
        )

    if sp <= 0:
        raise ValueError(
            f"Stop price must be positive, got {sp}. "
            "Provide a value greater than 0."
        )

    # Stop price and limit price must differ
    if price is not None and sp == float(price):
        raise ValueError(
            f"Stop price ({sp}) must differ from limit price ({float(price)}). "
            "The stop price triggers the order; the limit price is the execution price."
        )

    return sp
