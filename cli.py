"""
cli.py — CLI entry point for the Binance Futures Testnet Trading Bot.
Usage:
  python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
  python cli.py --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.001 --price 30000
  python cli.py --symbol BTCUSDT --side SELL --type STOP --quantity 0.001 --price 29000 --stop-price 29500
"""

import argparse
import logging
import sys

from bot.client import BinanceAPIError, BinanceClient
from bot.logging_config import setup_logger
from bot.orders import place_limit_order, place_market_order, place_stop_limit_order
from bot.validators import (
    validate_order_params,
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_stop_price,
    validate_symbol,
)

DIVIDER = "═" * 42


def print_request_summary(symbol, side, order_type, quantity, price=None, stop_price=None):
    print(DIVIDER)
    print("         ORDER REQUEST SUMMARY")
    print(DIVIDER)
    print(f"  Symbol   : {symbol}")
    print(f"  Side     : {side}")
    print(f"  Type     : {order_type}")
    print(f"  Quantity : {quantity}")
    if price is not None:
        print(f"  Price    : {price:.2f}")
    if stop_price is not None:
        print(f"  StopPrice: {stop_price:.2f}")
    print(DIVIDER)


def print_order_response(result: dict):
    print()
    print(DIVIDER)
    print("         ORDER RESPONSE")
    print(DIVIDER)
    print(f"  Order ID     : {result.get('orderId')}")
    print(f"  Status       : {result.get('status')}")
    print(f"  Executed Qty : {result.get('executedQty')}")
    print(f"  Avg Price    : {result.get('avgPrice')}")
    tif = result.get("timeInForce")
    if tif:
        print(f"  Time In Force: {tif}")
    if result.get("stopPrice") not in (None, "0", "0.00000"):
        print(f"  Stop Price   : {result.get('stopPrice')}")
    print(DIVIDER)
    print()
    print("✅ Order placed successfully!")


def main():
    setup_logger()
    log = logging.getLogger("trading_bot")
    log.info("Trading bot started. Interface: CLI")

    parser = argparse.ArgumentParser(
        description="Binance Futures Testnet Trading Bot",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001\n"
            "  python cli.py --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.001 --price 30000\n"
            "  python cli.py --symbol BTCUSDT --side SELL --type STOP --quantity 0.001 --price 29000 --stop-price 29500\n"
        ),
    )
    parser.add_argument("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
    parser.add_argument("--side", required=True, help="BUY or SELL")
    parser.add_argument("--type", required=True, dest="order_type", help="MARKET, LIMIT, or STOP")
    parser.add_argument("--quantity", required=True, type=float, help="Order quantity")
    parser.add_argument("--price", type=float, default=None, help="Limit price (LIMIT/STOP only)")
    parser.add_argument("--stop-price", type=float, default=None, dest="stop_price",
                        help="Stop trigger price (STOP only)")

    args = parser.parse_args()

    # --- Validate all inputs up-front ---
    try:
        symbol = validate_symbol(args.symbol)
        side = validate_side(args.side)
        order_type = validate_order_type(args.order_type)
        quantity = validate_quantity(args.quantity)
        price = validate_price(args.price) if args.price is not None else None
        stop_price = validate_stop_price(args.stop_price) if args.stop_price is not None else None
        validate_order_params(order_type, price=price, stop_price=stop_price)
    except ValueError as exc:
        log.warning("Validation failed: %s", exc)
        print(f"❌ Validation error: {exc}")
        sys.exit(1)

    print_request_summary(symbol, side, order_type, quantity, price, stop_price)
    print()
    print("Sending order to Binance Futures Testnet...")
    print()

    # --- Place order ---
    try:
        client = BinanceClient()
    except EnvironmentError as exc:
        print(f"❌ Configuration error: {exc}")
        sys.exit(1)

    try:
        if order_type == "MARKET":
            result = place_market_order(client, symbol, side, quantity)
        elif order_type == "LIMIT":
            result = place_limit_order(client, symbol, side, quantity, price)
        else:  # STOP
            result = place_stop_limit_order(client, symbol, side, quantity, price, stop_price)
    except ValueError as exc:
        log.warning("Validation failed: %s", exc)
        print(f"❌ Validation error: {exc}")
        sys.exit(1)
    except BinanceAPIError as exc:
        log.error("BinanceAPIError %s: %s", exc.code, exc.message)
        print(f"❌ API Error {exc.code}: {exc.message}")
        sys.exit(1)
    except Exception as exc:
        log.critical("Unexpected error: %s", exc, exc_info=True)
        print(f"❌ Network error: {exc}")
        sys.exit(1)

    print_order_response(result)


if __name__ == "__main__":
    main()
