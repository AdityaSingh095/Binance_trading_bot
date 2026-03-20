"""
validators.py — Pure input validation. No API calls, no side effects.
All functions raise ValueError with a human-readable message on failure.
"""

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP"}


def validate_symbol(symbol: str) -> str:
    """Strip, uppercase, and validate that symbol is non-empty and ends with USDT."""
    if not isinstance(symbol, str):
        raise ValueError("Symbol must be a non-empty string ending in USDT, e.g. BTCUSDT")
    symbol = symbol.strip().upper()
    if not symbol or not symbol.endswith("USDT"):
        raise ValueError("Symbol must be a non-empty string ending in USDT, e.g. BTCUSDT")
    return symbol


def validate_side(side: str) -> str:
    """Strip, uppercase, and validate that side is BUY or SELL."""
    if not isinstance(side, str):
        raise ValueError("Side must be BUY or SELL")
    side = side.strip().upper()
    if side not in VALID_SIDES:
        raise ValueError("Side must be BUY or SELL")
    return side


def validate_order_type(order_type: str) -> str:
    """Strip, uppercase, and validate that order_type is MARKET, LIMIT, or STOP."""
    if not isinstance(order_type, str):
        raise ValueError("Order type must be one of: MARKET, LIMIT, STOP")
    order_type = order_type.strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValueError("Order type must be one of: MARKET, LIMIT, STOP")
    return order_type


def validate_quantity(quantity) -> float:
    """Convert quantity to float and verify it is greater than zero."""
    try:
        quantity = float(quantity)
    except (TypeError, ValueError):
        raise ValueError("Quantity must be a valid number")
    if quantity <= 0:
        raise ValueError("Quantity must be greater than 0")
    return quantity


def validate_price(price) -> float:
    """Convert price to float and verify it is greater than zero."""
    try:
        price = float(price)
    except (TypeError, ValueError):
        raise ValueError("Price must be a valid number")
    if price <= 0:
        raise ValueError("Price must be greater than 0")
    return price


def validate_stop_price(stop_price) -> float:
    """Convert stop_price to float and verify it is greater than zero."""
    try:
        stop_price = float(stop_price)
    except (TypeError, ValueError):
        raise ValueError("Stop price must be a valid number greater than 0")
    if stop_price <= 0:
        raise ValueError("Stop price must be a valid number greater than 0")
    return stop_price


def validate_order_params(
    order_type: str,
    price: float | None,
    stop_price: float | None,
) -> None:
    """Cross-field validation after individual fields are validated."""
    if order_type == "MARKET":
        if price is not None:
            raise ValueError("MARKET orders do not accept a price")
    elif order_type == "LIMIT":
        if price is None:
            raise ValueError("price is required for LIMIT orders")
        if stop_price is not None:
            raise ValueError("LIMIT orders do not use stop_price")
    elif order_type == "STOP":
        if price is None:
            raise ValueError("price (limit price) is required for STOP orders")
        if stop_price is None:
            raise ValueError("stop_price is required for STOP orders")
