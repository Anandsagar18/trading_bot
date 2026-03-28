# bot/client.py

import time
import hmac
import hashlib
import requests
from urllib.parse import urlencode
from typing import Dict, Any, Optional

from config import settings
from bot.logging_config import get_logger

logger = get_logger(__name__)

BASE_URL = "https://testnet.binancefuture.com"


class BinanceFuturesClient:
    """
    Direct REST client for Binance Futures Testnet.
    Uses raw HMAC-SHA256 signed requests — bypasses python-binance's
    testnet URL misrouting entirely.
    """

    def __init__(self) -> None:
        self.api_key    = settings.API_KEY
        self.api_secret = settings.API_SECRET
        self.base_url   = BASE_URL
        self.session    = requests.Session()
        self.session.headers.update({
            "X-MBX-APIKEY": self.api_key,
            "Content-Type": "application/json",
        })
        logger.info("BinanceFuturesClient initialised → %s", self.base_url)

    # ── Signing ────────────────────────────────────────────────────────────

    def _sign(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Adds timestamp + HMAC-SHA256 signature to params dict."""
        params["timestamp"] = int(time.time() * 1000)
        query_string = urlencode(params)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    # ── HTTP helpers ───────────────────────────────────────────────────────

    def _post(self, endpoint: str, params: Dict[str, Any]) -> Dict[str, Any]:
        signed = self._sign(params)
        url    = self.base_url + endpoint
        logger.info("POST %s | params=%s", url, {k: v for k, v in signed.items() if k != "signature"})
        try:
            resp = self.session.post(url, params=signed, timeout=10)
            data = resp.json()
            if resp.status_code != 200:
                code = data.get("code", resp.status_code)
                msg  = data.get("msg", "Unknown error")
                logger.error("API error | code=%s | msg=%s", code, msg)
                raise BinanceFuturesAPIError(code=code, message=msg, status_code=resp.status_code)
            logger.info("RESPONSE %s | %s", endpoint, data)
            return data
        except requests.exceptions.Timeout:
            logger.error("Request timed out: %s", url)
            raise NetworkError("Request timed out. Check your connection.")
        except requests.exceptions.ConnectionError as exc:
            logger.error("Connection error: %s", str(exc))
            raise NetworkError(f"Connection failed: {exc}")

    def _get(self, endpoint: str, params: Dict[str, Any]) -> Any:
        signed = self._sign(params)
        url    = self.base_url + endpoint
        logger.info("GET %s | params=%s", url, {k: v for k, v in signed.items() if k != "signature"})
        try:
            resp = self.session.get(url, params=signed, timeout=10)
            data = resp.json()
            if resp.status_code != 200:
                code = data.get("code", resp.status_code)
                msg  = data.get("msg", "Unknown error")
                logger.error("API error | code=%s | msg=%s", code, msg)
                raise BinanceFuturesAPIError(code=code, message=msg, status_code=resp.status_code)
            return data
        except requests.exceptions.Timeout:
            raise NetworkError("Request timed out.")
        except requests.exceptions.ConnectionError as exc:
            raise NetworkError(f"Connection failed: {exc}")

    # ── Public account helpers (used by preflight) ─────────────────────────

    def get_mark_price(self, symbol: str) -> float:
        """Returns the current mark price for a symbol."""
        data = self._get_unsigned("/fapi/v1/premiumIndex", {"symbol": symbol})
        return float(data["markPrice"])

    def get_account_balance(self) -> list:
        """Returns futures account balance list."""
        return self._get("/fapi/v2/balance", {})

    def get_position_info(self, symbol: str) -> list:
        """Returns position information including leverage."""
        return self._get("/fapi/v2/positionRisk", {"symbol": symbol})

    def _get_unsigned(self, endpoint: str, params: Dict[str, Any]) -> Any:
        """GET without signing — for public endpoints."""
        url = self.base_url + endpoint
        resp = self.session.get(url, params=params, timeout=10)
        data = resp.json()
        if resp.status_code != 200:
            raise BinanceFuturesAPIError(
                code=data.get("code", resp.status_code),
                message=data.get("msg", "Unknown"),
                status_code=resp.status_code,
            )
        return data

    # ── Order methods ──────────────────────────────────────────────────────

    def place_market_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
    ) -> Dict[str, Any]:
        """
        Places a MARKET order on Binance Futures Testnet.

        Args:
            symbol:   Trading pair (e.g., 'BTCUSDT').
            side:     'BUY' or 'SELL'.
            quantity: Order quantity.

        Returns:
            Raw API response dict.
        """
        params = {
            "symbol":   symbol,
            "side":     side,
            "type":     "MARKET",
            "quantity": quantity,
        }
        return self._post("/fapi/v1/order", params)

    def place_limit_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        price: float,
    ) -> Dict[str, Any]:
        """
        Places a LIMIT GTC order on Binance Futures Testnet.

        Args:
            symbol:   Trading pair (e.g., 'BTCUSDT').
            side:     'BUY' or 'SELL'.
            quantity: Order quantity.
            price:    Limit price.

        Returns:
            Raw API response dict.
        """
        params = {
            "symbol":      symbol,
            "side":        side,
            "type":        "LIMIT",
            "quantity":    quantity,
            "price":       price,
            "timeInForce": "GTC",
        }
        return self._post("/fapi/v1/order", params)
    
    def get_order_status(self, symbol: str, order_id: int) -> Dict[str, Any]:
        """
        Fetches the current status of an order by ID.

        Args:
            symbol:   Trading pair (e.g., 'BTCUSDT').
            order_id: The order ID returned from place_order.

        Returns:
            Raw API response dict with status, executedQty, avgPrice, etc.
        """
        params = {
            "symbol":  symbol,
            "orderId": order_id,
        }
        return self._get("/fapi/v1/order", params)


# ── Custom exceptions ──────────────────────────────────────────────────────

class BinanceFuturesAPIError(Exception):
    """Raised when the Binance Futures API returns a non-200 response."""
    def __init__(self, code: int, message: str, status_code: int = 400):
        self.code        = code
        self.message     = message
        self.status_code = status_code
        super().__init__(f"APIError(code={code}): {message}")


class NetworkError(Exception):
    """Raised on connection/timeout failures."""
    pass