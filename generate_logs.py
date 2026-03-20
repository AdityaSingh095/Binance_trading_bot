"""
generate_logs.py — Runs a MARKET BUY and a LIMIT SELL order against Binance
Futures Testnet and writes the results to logs/trading_bot.log.

Usage:
    python generate_logs.py

Requirements:
    - .env must exist with BINANCE_API_KEY and BINANCE_API_SECRET set.
    - The account must have sufficient testnet margin (testnet balances reset
      periodically; visit https://testnet.binancefuture.com to top up).
"""

import sys

from bot.client import BinanceAPIError, BinanceClient
from bot.logging_config import setup_logger
from bot.orders import place_limit_order, place_market_order

# ── Configuration ────────────────────────────────────────────────────────────
SYMBOL = "BTCUSDT"
MARKET_SIDE = "BUY"
MARKET_QTY = 0.001

LIMIT_SIDE = "SELL"
LIMIT_QTY = 0.001
LIMIT_PRICE = 150000.0  # Far above market → stays as NEW (open order), never fills immediately
# ─────────────────────────────────────────────────────────────────────────────


def run():
    log = setup_logger()
    log.info("=== generate_logs.py started ===")

    try:
        client = BinanceClient()
    except EnvironmentError as exc:
        print(f"❌ Configuration error: {exc}")
        print("   Make sure .env exists with BINANCE_API_KEY and BINANCE_API_SECRET.")
        sys.exit(1)

    # ── 1. MARKET BUY ────────────────────────────────────────────────────────
    print(f"\n[1/2] Placing MARKET {MARKET_SIDE} — {SYMBOL} qty={MARKET_QTY} ...")
    try:
        result = place_market_order(client, SYMBOL, MARKET_SIDE, MARKET_QTY)
        print(f"      ✅ orderId={result['orderId']}  status={result['status']}  "
              f"executedQty={result['executedQty']}  avgPrice={result['avgPrice']}")
    except BinanceAPIError as exc:
        print(f"      ❌ API Error {exc.code}: {exc.message}")
        log.error("MARKET order failed — %s: %s", exc.code, exc.message)
    except Exception as exc:
        print(f"      ❌ Error: {exc}")
        log.error("MARKET order unexpected error: %s", exc, exc_info=True)

    # ── 2. LIMIT SELL ────────────────────────────────────────────────────────
    print(f"\n[2/2] Placing LIMIT {LIMIT_SIDE} — {SYMBOL} qty={LIMIT_QTY} price={LIMIT_PRICE:.2f} ...")
    try:
        result = place_limit_order(client, SYMBOL, LIMIT_SIDE, LIMIT_QTY, LIMIT_PRICE)
        print(f"      ✅ orderId={result['orderId']}  status={result['status']}  "
              f"executedQty={result['executedQty']}  price={result['price']}")
    except BinanceAPIError as exc:
        print(f"      ❌ API Error {exc.code}: {exc.message}")
        log.error("LIMIT order failed — %s: %s", exc.code, exc.message)
    except Exception as exc:
        print(f"      ❌ Error: {exc}")
        log.error("LIMIT order unexpected error: %s", exc, exc_info=True)

    print(f"\n✅ Done. Log written to logs/trading_bot.log\n")
    log.info("=== generate_logs.py finished ===")


if __name__ == "__main__":
    run()
