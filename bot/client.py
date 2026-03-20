"""
client.py — Thin wrapper around Binance Futures REST API.
Handles HMAC-SHA256 authentication, request dispatch, and error parsing.
No business logic.
"""

import hashlib
import hmac
import logging
import os
import time
import urllib.parse

import requests
from dotenv import load_dotenv

BASE_URL = "https://testnet.binancefuture.com"

logger = logging.getLogger("trading_bot")


class BinanceAPIError(Exception):
    """Raised when Binance returns a non-200 HTTP response or an API-level error."""

    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message
        super().__init__(f"Binance API Error {code}: {message}")


class BinanceClient:
    def __init__(self):
        load_dotenv()
        self.api_key = os.environ.get("BINANCE_API_KEY", "").strip()
        self.api_secret = os.environ.get("BINANCE_API_SECRET", "").strip()

        if not self.api_key or not self.api_secret:
            raise EnvironmentError(
                "BINANCE_API_KEY and BINANCE_API_SECRET must be set in the .env file."
            )

        self.session = requests.Session()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _get_timestamp(self) -> int:
        """Return current epoch time in milliseconds."""
        return int(time.time() * 1000)

    def _sign(self, params: dict) -> str:
        """
        Encode params as a URL query string and return its HMAC-SHA256 hex digest.
        IMPORTANT: Always use urlencode, never json.dumps.
        """
        query_string = urllib.parse.urlencode(params)
        secret_bytes = self.api_secret.encode("utf-8")
        query_bytes = query_string.encode("utf-8")
        return hmac.new(secret_bytes, query_bytes, hashlib.sha256).hexdigest()

    def _signed_request(self, method: str, endpoint: str, params: dict) -> dict:
        """
        Add timestamp + signature to params, send request, return parsed JSON.
        ALL communication goes via query string (params=), never json= or data=.
        """
        params["timestamp"] = self._get_timestamp()
        params["signature"] = self._sign(params)

        headers = {"X-MBX-APIKEY": self.api_key}

        # Log request without exposing signature
        params_log = {k: v for k, v in params.items() if k != "signature"}
        logger.debug("REQUEST %s %s | params (no secret): %s", method, endpoint, params_log)

        try:
            response = self.session.request(
                method,
                BASE_URL + endpoint,
                params=params,
                headers=headers,
                timeout=10,
            )
            response.raise_for_status()
        except requests.exceptions.ConnectionError as exc:
            logger.error("Network error: %s", exc)
            raise BinanceAPIError(-1, "Network error: could not reach Binance testnet") from exc
        except requests.exceptions.Timeout as exc:
            logger.error("Request timed out: %s", exc)
            raise BinanceAPIError(-1, "Request timed out") from exc
        except requests.exceptions.HTTPError:
            try:
                error_data = response.json()
                code = error_data.get("code", -1)
                msg = error_data.get("msg", response.text[:200])
            except Exception:
                raise BinanceAPIError(-1, response.text[:200])
            logger.error("BinanceAPIError %s: %s", code, msg)
            raise BinanceAPIError(code, msg)

        logger.debug("RESPONSE %s: %s", response.status_code, response.text[:500])
        return response.json()

    # ------------------------------------------------------------------
    # Public API methods
    # ------------------------------------------------------------------

    def place_order(self, **kwargs) -> dict:
        """Forward raw order params to POST /fapi/v1/order."""
        return self._signed_request("POST", "/fapi/v1/order", params=kwargs)

    def get_exchange_info(self) -> dict:
        """GET /fapi/v1/exchangeInfo — no auth required."""
        response = self.session.get(
            BASE_URL + "/fapi/v1/exchangeInfo",
            timeout=10,
        )
        response.raise_for_status()
        return response.json()

    def get_account_info(self) -> dict:
        """GET /fapi/v2/account — signed."""
        return self._signed_request("GET", "/fapi/v2/account", params={})
