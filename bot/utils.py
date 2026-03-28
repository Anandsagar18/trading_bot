# bot/utils.py

from typing import Any, Optional


def safe_float(value: Any, default: float = 0.0) -> float:
    """
    Safely converts a value to float.

    Args:
        value:   The value to convert.
        default: The default to return if conversion fails.

    Returns:
        The float representation of value, or default on failure.
    """
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def format_order_output(order_data: dict) -> str:
    """
    Formats the structured order response dictionary into a human-readable
    string for CLI display.

    Args:
        order_data: Dictionary with keys: order_id, status,
                    executed_qty, avg_price.

    Returns:
        A formatted multi-line string.
    """
    order_id     = order_data.get("order_id", "N/A")
    status       = order_data.get("status", "N/A")
    executed_qty = order_data.get("executed_qty", "N/A")
    avg_price    = order_data.get("avg_price", "N/A")

    lines = [
        "\n===== RESPONSE =====",
        f"Order ID     : {order_id}",
        f"Status       : {status}",
        f"Executed Qty : {executed_qty}",
        f"Avg Price    : {avg_price}",
        "=" * 21,
    ]
    return "\n".join(lines)


def format_order_summary(
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: Optional[float] = None,
) -> str:
    """
    Formats a summary of the order parameters before submission.

    Args:
        symbol:     Trading pair symbol.
        side:       'BUY' or 'SELL'.
        order_type: 'MARKET' or 'LIMIT'.
        quantity:   Order quantity.
        price:      Limit price (optional).

    Returns:
        A formatted multi-line string.
    """
    lines = [
        "\n===== ORDER SUMMARY =====",
        f"Symbol   : {symbol}",
        f"Side     : {side}",
        f"Type     : {order_type}",
        f"Quantity : {quantity}",
    ]
    if price is not None:
        lines.append(f"Price    : {price}")
    lines.append("=" * 25)
    return "\n".join(lines)