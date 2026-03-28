# tests/test_orders.py

import pytest
from unittest.mock import MagicMock, patch

from bot import orders
from bot.validators import validate_all
from binance.exceptions import BinanceAPIException


# ---------------------------------------------------------------------------
# Validator tests
# ---------------------------------------------------------------------------

class TestValidators:

    def test_valid_market_order(self):
        result = validate_all("BTCUSDT", "BUY", "MARKET", 0.001)
        assert result["symbol"] == "BTCUSDT"
        assert result["side"] == "BUY"
        assert result["order_type"] == "MARKET"
        assert result["quantity"] == 0.001
        assert result["price"] is None

    def test_valid_limit_order(self):
        result = validate_all("ETHUSDT", "SELL", "LIMIT", 1.5, 2000.0)
        assert result["price"] == 2000.0

    def test_invalid_symbol_raises(self):
        with pytest.raises(ValueError, match="Symbol"):
            validate_all("", "BUY", "MARKET", 0.001)

    def test_invalid_side_raises(self):
        with pytest.raises(ValueError, match="side"):
            validate_all("BTCUSDT", "HOLD", "MARKET", 0.001)

    def test_invalid_order_type_raises(self):
        with pytest.raises(ValueError, match="order type"):
            validate_all("BTCUSDT", "BUY", "STOP", 0.001)

    def test_negative_quantity_raises(self):
        with pytest.raises(ValueError, match="greater than zero"):
            validate_all("BTCUSDT", "BUY", "MARKET", -1)

    def test_limit_without_price_raises(self):
        with pytest.raises(ValueError, match="Price is required"):
            validate_all("BTCUSDT", "BUY", "LIMIT", 0.001, price=None)


# ---------------------------------------------------------------------------
# Orders tests (mocked client)
# ---------------------------------------------------------------------------

MOCK_RAW_RESPONSE = {
    "orderId": 123456,
    "status": "FILLED",
    "executedQty": "0.001",
    "avgPrice": "42000.00",
}


class TestPlaceOrder:

    @patch("bot.orders.BinanceFuturesClient")
    def test_market_order_returns_structured_dict(self, MockClient):
        instance = MockClient.return_value
        instance.place_market_order.return_value = MOCK_RAW_RESPONSE

        result = orders.place_order("BTCUSDT", "BUY", "MARKET", 0.001)

        assert result["order_id"] == 123456
        assert result["status"] == "FILLED"
        assert result["executed_qty"] == 0.001
        assert result["avg_price"] == 42000.0
        instance.place_market_order.assert_called_once_with(
            symbol="BTCUSDT", side="BUY", quantity=0.001
        )

    @patch("bot.orders.BinanceFuturesClient")
    def test_limit_order_returns_structured_dict(self, MockClient):
        instance = MockClient.return_value
        instance.place_limit_order.return_value = MOCK_RAW_RESPONSE

        result = orders.place_order("BTCUSDT", "BUY", "LIMIT", 0.001, price=42000.0)

        assert result["order_id"] == 123456
        instance.place_limit_order.assert_called_once_with(
            symbol="BTCUSDT", side="BUY", quantity=0.001, price=42000.0
        )

    @patch("bot.orders.BinanceFuturesClient")
    def test_api_exception_propagates(self, MockClient):
        instance = MockClient.return_value
        instance.place_market_order.side_effect = BinanceAPIException(
            MagicMock(status_code=400), 400, '{"msg": "Bad request"}'
        )
        with pytest.raises(BinanceAPIException):
            orders.place_order("BTCUSDT", "BUY", "MARKET", 0.001)

    def test_invalid_input_raises_value_error(self):
        with pytest.raises(ValueError):
            orders.place_order("", "BUY", "MARKET", 0.001)