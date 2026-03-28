# bot/orders.py

import time
from typing import Optional, Dict, Any

from bot.client import BinanceFuturesClient, BinanceFuturesAPIError, NetworkError
from bot.validators import validate_all
from bot.preflight import run_preflight_checks, PreflightError
from bot.utils import safe_float
from bot.logging_config import get_logger

logger = get_logger(__name__)

# Polling config
POLL_MAX_ATTEMPTS = 8
POLL_INTERVAL_SEC = 0.5   # wait 500ms between attempts


def _parse_order_response(raw: Dict[str, Any]) -> Dict[str, Any]:
    """Normalises raw Binance API response into structured dict."""
    return {
        "order_id":     raw.get("orderId", "N/A"),
        "status":       raw.get("status", "UNKNOWN"),
        "executed_qty": safe_float(raw.get("executedQty", 0)),
        "avg_price":    safe_float(raw.get("avgPrice", 0)),
    }


def _poll_until_filled(
    client: BinanceFuturesClient,
    symbol: str,
    order_id: int,
    order_type: str,
) -> Dict[str, Any]:
    """
    Polls the order status endpoint until the order reaches a terminal state
    (FILLED, CANCELED, EXPIRED, REJECTED) or max attempts are exhausted.

    For MARKET orders this typically resolves on the first or second poll.
    For LIMIT orders we return immediately after confirming NEW status.

    Args:
        client:     BinanceFuturesClient instance.
        symbol:     Trading pair.
        order_id:   The placed order's ID.
        order_type: 'MARKET' or 'LIMIT'.

    Returns:
        Final parsed order dict.
    """
    TERMINAL_STATES = {"FILLED", "CANCELED", "EXPIRED", "REJECTED"}

    # LIMIT orders are not expected to fill immediately — return as-is
    if order_type == "LIMIT":
        logger.info(
            "LIMIT order %s placed. Skipping fill poll — "
            "status will update asynchronously.", order_id
        )
        return None  # caller will use the original place response

    logger.info(
        "Polling order %s for fill status (max %d attempts)...",
        order_id, POLL_MAX_ATTEMPTS
    )

    for attempt in range(1, POLL_MAX_ATTEMPTS + 1):
        time.sleep(POLL_INTERVAL_SEC)
        try:
            raw = client.get_order_status(symbol=symbol, order_id=order_id)
            status = raw.get("status", "UNKNOWN")
            logger.info(
                "Poll attempt %d/%d | order=%s | status=%s",
                attempt, POLL_MAX_ATTEMPTS, order_id, status
            )
            if status in TERMINAL_STATES:
                logger.info(
                    "Order %s reached terminal state: %s", order_id, status
                )
                return _parse_order_response(raw)
        except (BinanceFuturesAPIError, NetworkError) as exc:
            logger.warning(
                "Poll attempt %d failed: %s — retrying...", attempt, exc
            )

    # Max attempts reached — return last known state
    logger.warning(
        "Order %s did not reach terminal state after %d polls. "
        "Returning last known status.",
        order_id, POLL_MAX_ATTEMPTS
    )
    try:
        raw = client.get_order_status(symbol=symbol, order_id=order_id)
        return _parse_order_response(raw)
    except Exception as exc:
        logger.error("Final status fetch failed: %s", exc)
        return {
            "order_id":     order_id,
            "status":       "UNKNOWN (poll timeout)",
            "executed_qty": 0.0,
            "avg_price":    0.0,
        }


def place_order(
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: Optional[float] = None,
    skip_preflight: bool = False,
) -> Dict[str, Any]:
    """
    Business-logic entry point for placing a futures order.

    Flow:
        1. Validate inputs
        2. Pre-flight checks (balance, notional, margin)
        3. Place order via client
        4. Poll for final fill status (MARKET orders only)
        5. Return structured result

    Args:
        symbol:          Trading pair (e.g., 'BTCUSDT').
        side:            'BUY' or 'SELL'.
        order_type:      'MARKET' or 'LIMIT'.
        quantity:        Order quantity.
        price:           Limit price — required for LIMIT orders.
        skip_preflight:  Bypass pre-flight checks (useful in tests).

    Returns:
        {
            "order_id":     int | str,
            "status":       str,
            "executed_qty": float,
            "avg_price":    float,
        }
    """
    logger.info(
        "place_order | %s %s %s qty=%s price=%s",
        side, order_type, symbol, quantity, price
    )

    # ── 1. Validate ──────────────────────────────────────────────────────
    try:
        validated = validate_all(symbol, side, order_type, quantity, price)
    except ValueError as exc:
        logger.error("Validation error: %s", exc)
        raise

    v_symbol     = validated["symbol"]
    v_side       = validated["side"]
    v_order_type = validated["order_type"]
    v_qty        = validated["quantity"]
    v_price      = validated["price"]

    # ── 2. Client ────────────────────────────────────────────────────────
    client = BinanceFuturesClient()

    # ── 3. Pre-flight ────────────────────────────────────────────────────
    if not skip_preflight:
        run_preflight_checks(
            client, v_symbol, v_side, v_order_type, v_qty, v_price
        )

    # ── 4. Place order ───────────────────────────────────────────────────
    try:
        if v_order_type == "MARKET":
            raw = client.place_market_order(v_symbol, v_side, v_qty)
        else:
            raw = client.place_limit_order(v_symbol, v_side, v_qty, v_price)
    except (BinanceFuturesAPIError, NetworkError):
        raise
    except Exception as exc:
        raise RuntimeError(f"Unexpected error: {exc}") from exc

    placed = _parse_order_response(raw)
    logger.info("Order placed: %s", placed)

    # ── 5. Poll for fill (MARKET only) ───────────────────────────────────
    if v_order_type == "MARKET" and placed["status"] not in {"FILLED", "REJECTED", "CANCELED"}:
        logger.info(
            "MARKET order status is '%s' — polling for fill...",
            placed["status"]
        )
        polled = _poll_until_filled(
            client=client,
            symbol=v_symbol,
            order_id=placed["order_id"],
            order_type=v_order_type,
        )
        if polled:
            return polled

    return placed