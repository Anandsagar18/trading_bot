# bot/validators.py

from typing import Optional

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT"}


def validate_symbol(symbol: str) -> str:
    """
    Validates that the trading symbol is a non-empty uppercase string.

    Args:
        symbol: The trading pair symbol (e.g., 'BTCUSDT').

    Returns:
        The validated and uppercased symbol.

    Raises:
        ValueError: If the symbol is invalid.
    """
    if not isinstance(symbol, str) or not symbol.strip():
        raise ValueError("Symbol must be a non-empty string (e.g., 'BTCUSDT').")
    cleaned = symbol.strip().upper()
    if not cleaned.isalpha():
        raise ValueError(
            f"Symbol '{cleaned}' must contain only alphabetic characters."
        )
    return cleaned


def validate_side(side: str) -> str:
    """
    Validates the order side.

    Args:
        side: Must be 'BUY' or 'SELL'.

    Returns:
        The validated and uppercased side string.

    Raises:
        ValueError: If the side is not 'BUY' or 'SELL'.
    """
    if not isinstance(side, str):
        raise ValueError("Side must be a string.")
    cleaned = side.strip().upper()
    if cleaned not in VALID_SIDES:
        raise ValueError(
            f"Invalid side '{cleaned}'. Must be one of: {', '.join(VALID_SIDES)}."
        )
    return cleaned


def validate_order_type(order_type: str) -> str:
    """
    Validates the order type.

    Args:
        order_type: Must be 'MARKET' or 'LIMIT'.

    Returns:
        The validated and uppercased order type string.

    Raises:
        ValueError: If the order type is not recognized.
    """
    if not isinstance(order_type, str):
        raise ValueError("Order type must be a string.")
    cleaned = order_type.strip().upper()
    if cleaned not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Invalid order type '{cleaned}'. Must be one of: {', '.join(VALID_ORDER_TYPES)}."
        )
    return cleaned


def validate_quantity(quantity: float) -> float:
    """
    Validates that quantity is a positive number.

    Args:
        quantity: The order quantity.

    Returns:
        The validated quantity as a float.

    Raises:
        ValueError: If quantity is not a positive number.
    """
    try:
        qty = float(quantity)
    except (TypeError, ValueError):
        raise ValueError(f"Quantity '{quantity}' must be a valid number.")
    if qty <= 0:
        raise ValueError(f"Quantity must be greater than zero. Got: {qty}.")
    return qty


def validate_price(price: Optional[float], order_type: str) -> Optional[float]:
    """
    Validates the price field depending on the order type.

    Args:
        price: The limit price. Required for LIMIT orders.
        order_type: The type of order ('MARKET' or 'LIMIT').

    Returns:
        Validated price as float, or None for MARKET orders.

    Raises:
        ValueError: If price is missing for LIMIT orders or invalid.
    """
    order_type = order_type.strip().upper()

    if order_type == "LIMIT":
        if price is None:
            raise ValueError("Price is required for LIMIT orders.")
        try:
            p = float(price)
        except (TypeError, ValueError):
            raise ValueError(f"Price '{price}' must be a valid number.")
        if p <= 0:
            raise ValueError(f"Price must be greater than zero. Got: {p}.")
        return p

    # MARKET order — price must not be supplied (or is silently ignored)
    return None


def validate_all(
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: Optional[float] = None,
) -> dict:
    """
    Runs all validations and returns a clean validated parameter dictionary.

    Args:
        symbol:     Trading pair symbol.
        side:       'BUY' or 'SELL'.
        order_type: 'MARKET' or 'LIMIT'.
        quantity:   Order quantity.
        price:      Limit price (required for LIMIT orders).

    Returns:
        A dict with validated fields: symbol, side, order_type, quantity, price.
    """
    v_symbol = validate_symbol(symbol)
    v_side = validate_side(side)
    v_type = validate_order_type(order_type)
    v_qty = validate_quantity(quantity)
    v_price = validate_price(price, v_type)

    return {
        "symbol": v_symbol,
        "side": v_side,
        "order_type": v_type,
        "quantity": v_qty,
        "price": v_price,
    }