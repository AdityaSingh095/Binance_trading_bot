"""
orders.py — Order placement logic.
Owns all validation calls, symbol pre-flight check, and API invocation.
Returns structured result dicts via format_order_response().
"""

import logging

from bot.client import BinanceClient, BinanceAPIError  # noqa: F401 — re-exported for convenience
from bot.validators import (
    validate_order_params,
    validate_price,
    validate_quantity,
    validate_side,
    validate_stop_price,
    validate_symbol,
)

logger = logging.getLogger("trading_bot")


# ---------------------------------------------------------------------------
# Symbol pre-flight check — the only place that calls get_exchange_info()
# ---------------------------------------------------------------------------

def _check_symbol_exists(client: BinanceClient, symbol: str) -> None:
    """
    Verify that `symbol` exists and is actively trading on Binance Futures Testnet.
    Raises ValueError if not found or not active.
    Network/API errors propagate as-is.
    """
    info = client.get_exchange_info()
    for entry in info.get("symbols", []):
        if entry.get("symbol") == symbol and entry.get("status") == "TRADING":
            return
    raise ValueError(
        f"Symbol '{symbol}' not found or not active on Binance Futures Testnet"
    )


# ---------------------------------------------------------------------------
# Response formatter
# ---------------------------------------------------------------------------

def format_order_response(raw_response: dict) -> dict:
    """
    Extract key fields from the raw Binance response.
    Uses .get() with None defaults — never crashes on partial responses.
    """
    return {
        "orderId": raw_response.get("orderId"),
        "symbol": raw_response.get("symbol"),
        "status": raw_response.get("status"),
        "side": raw_response.get("side"),
        "type": raw_response.get("type"),
        "origQty": raw_response.get("origQty"),
        "executedQty": raw_response.get("executedQty"),
        "avgPrice": raw_response.get("avgPrice"),
        "price": raw_response.get("price"),
        "stopPrice": raw_response.get("stopPrice"),
        "timeInForce": raw_response.get("timeInForce"),
        "updateTime": raw_response.get("updateTime"),
    }


# ---------------------------------------------------------------------------
# Order placement functions
# ---------------------------------------------------------------------------

def place_market_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    quantity: float,
) -> dict:
    """Validate inputs, confirm symbol exists, then place a MARKET order."""
    symbol = validate_symbol(symbol)
    side = validate_side(side)
    quantity = validate_quantity(quantity)
    validate_order_params("MARKET", price=None, stop_price=None)

    _check_symbol_exists(client, symbol)

    params = {
        "symbol": symbol,
        "side": side,
        "type": "MARKET",
        "quantity": quantity,
    }

    logger.info("Placing MARKET %s order: %s qty=%s", side, symbol, quantity)
    raw = client.place_order(**params)
    result = format_order_response(raw)
    logger.info(
        "Order placed successfully. orderId=%s status=%s",
        result.get("orderId"),
        result.get("status"),
    )
    return result


def place_limit_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    quantity: float,
    price: float,
) -> dict:
    """Validate inputs, confirm symbol exists, then place a LIMIT GTC order."""
    symbol = validate_symbol(symbol)
    side = validate_side(side)
    quantity = validate_quantity(quantity)
    price = validate_price(price)
    validate_order_params("LIMIT", price=price, stop_price=None)

    _check_symbol_exists(client, symbol)

    # Price must be a string with 2 decimal places to satisfy Binance precision rules
    params = {
        "symbol": symbol,
        "side": side,
        "type": "LIMIT",
        "quantity": quantity,
        "price": f"{price:.2f}",
        "timeInForce": "GTC",
    }

    logger.info("Placing LIMIT %s order: %s qty=%s price=%s", side, symbol, quantity, price)
    raw = client.place_order(**params)
    result = format_order_response(raw)
    logger.info(
        "Order placed successfully. orderId=%s status=%s",
        result.get("orderId"),
        result.get("status"),
    )
    return result


def place_stop_limit_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    quantity: float,
    price: float,
    stop_price: float,
) -> dict:
    """
    Validate inputs, confirm symbol exists, then place a STOP (stop-limit) order.
    Binance USDT-M Futures uses type=STOP for stop-limit orders.
    price     = limit execution price (executed at this price or better once triggered)
    stopPrice = market trigger price (order activates when market hits this level)
    """
    symbol = validate_symbol(symbol)
    side = validate_side(side)
    quantity = validate_quantity(quantity)
    price = validate_price(price)
    stop_price = validate_stop_price(stop_price)
    validate_order_params("STOP", price=price, stop_price=stop_price)

    _check_symbol_exists(client, symbol)

    params = {
        "symbol": symbol,
        "side": side,
        "type": "STOP",
        "quantity": quantity,
        "price": f"{price:.2f}",
        "stopPrice": f"{stop_price:.2f}",
        "timeInForce": "GTC",
    }

    logger.info(
        "Placing STOP-LIMIT %s order: %s qty=%s price=%s stopPrice=%s",
        side, symbol, quantity, price, stop_price,
    )
    raw = client.place_order(**params)
    result = format_order_response(raw)
    logger.info(
        "Order placed successfully. orderId=%s status=%s",
        result.get("orderId"),
        result.get("status"),
    )
    return result
