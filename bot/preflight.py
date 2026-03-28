# bot/preflight.py

from typing import Optional, Dict, Any
from bot.logging_config import get_logger

logger = get_logger(__name__)

MIN_NOTIONAL_USDT = 100.0


class PreflightError(Exception):
    pass


def get_symbol_price(client, symbol: str) -> float:
    try:
        price = client.get_mark_price(symbol)
        logger.info("Mark price for %s: %.4f", symbol, price)
        return price
    except Exception as exc:
        raise PreflightError(f"Could not fetch mark price for '{symbol}': {exc}") from exc


def get_available_balance(client, asset: str = "USDT") -> float:
    try:
        balances = client.get_account_balance()
        for entry in balances:
            if entry.get("asset") == asset:
                balance = float(entry["availableBalance"])
                logger.info("Available %s: %.4f", asset, balance)
                return balance
        raise PreflightError(f"Asset '{asset}' not found in account.")
    except PreflightError:
        raise
    except Exception as exc:
        raise PreflightError(f"Could not fetch balance: {exc}") from exc


def get_leverage(client, symbol: str) -> int:
    try:
        positions = client.get_position_info(symbol)
        if positions:
            lev = int(positions[0].get("leverage", 1))
            logger.info("Leverage for %s: %sx", symbol, lev)
            return lev
        return 1
    except Exception as exc:
        logger.warning("Could not fetch leverage: %s. Defaulting to 1x.", exc)
        return 1


def check_min_notional(symbol: str, quantity: float, mark_price: float) -> None:
    notional = quantity * mark_price
    logger.info("Notional: %.4f * %.4f = $%.2f USDT", quantity, mark_price, notional)
    if notional < MIN_NOTIONAL_USDT:
        min_qty = MIN_NOTIONAL_USDT / mark_price
        raise PreflightError(
            f"Order notional ${notional:.2f} is below minimum ${MIN_NOTIONAL_USDT:.0f} USDT.\n"
            f"  → At ${mark_price:,.2f}/unit, minimum qty for {symbol} ≈ {min_qty:.6f}"
        )


def check_margin(quantity: float, mark_price: float, leverage: int, available: float) -> None:
    required = (quantity * mark_price) / leverage
    logger.info("Margin required: $%.2f | available: $%.2f | leverage: %sx",
                required, available, leverage)
    if available < required:
        raise PreflightError(
            f"Insufficient margin.\n"
            f"  → Required : ${required:,.2f} USDT  (at {leverage}x leverage)\n"
            f"  → Available: ${available:,.2f} USDT\n"
            f"  → Reduce quantity or increase leverage."
        )


def run_preflight_checks(
    client_instance,
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: Optional[float] = None,
) -> Dict[str, Any]:
    logger.info("Running preflight | %s %s %s qty=%s", side, order_type, symbol, quantity)

    mark_price   = get_symbol_price(client_instance, symbol)
    check_price  = price if (order_type == "LIMIT" and price) else mark_price

    check_min_notional(symbol, quantity, check_price)

    available = get_available_balance(client_instance, "USDT")
    leverage  = get_leverage(client_instance, symbol)
    check_margin(quantity, check_price, leverage, available)

    logger.info("✓ All preflight checks passed.")
    return {"mark_price": mark_price, "available_balance": available, "leverage": leverage}