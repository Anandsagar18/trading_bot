# cli.py

import argparse
import sys

from bot.validators import validate_all
from bot.utils import format_order_output, format_order_summary
from bot.logging_config import get_logger
from bot.preflight import PreflightError
from bot.client import BinanceFuturesAPIError, NetworkError
from bot import orders

logger = get_logger(__name__)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Binance Futures Testnet CLI Trading Bot",
    )
    parser.add_argument("--symbol",   type=str,   required=True)
    parser.add_argument("--side",     type=str,   required=True, choices=["BUY", "SELL"])
    parser.add_argument("--type",     dest="order_type", type=str, required=True, choices=["MARKET", "LIMIT"])
    parser.add_argument("--quantity", type=float, required=True)
    parser.add_argument("--price",    type=float, required=False, default=None)
    return parser


def main() -> None:
    parser = build_parser()
    args   = parser.parse_args()

    # Validate
    try:
        validated = validate_all(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
        )
    except ValueError as exc:
        print(f"\n[INPUT ERROR] {exc}", file=sys.stderr)
        sys.exit(1)

    # Summary
    print(format_order_summary(
        symbol=validated["symbol"],
        side=validated["side"],
        order_type=validated["order_type"],
        quantity=validated["quantity"],
        price=validated["price"],
    ))

    # Place
    try:
        result = orders.place_order(
            symbol=validated["symbol"],
            side=validated["side"],
            order_type=validated["order_type"],
            quantity=validated["quantity"],
            price=validated["price"],
        )
    except ValueError as exc:
        print(f"\n[INPUT ERROR] {exc}", file=sys.stderr)
        sys.exit(1)
    except PreflightError as exc:
        print(f"\n[PRE-FLIGHT FAILED]\n{exc}", file=sys.stderr)
        sys.exit(1)
    except BinanceFuturesAPIError as exc:
        print(f"\n[API ERROR] code={exc.code} → {exc.message}", file=sys.stderr)
        sys.exit(1)
    except NetworkError as exc:
        print(f"\n[NETWORK ERROR] {exc}", file=sys.stderr)
        sys.exit(1)
    except RuntimeError as exc:
        print(f"\n[ERROR] {exc}", file=sys.stderr)
        sys.exit(1)

    print(format_order_output(result))


if __name__ == "__main__":
    main()
