"""
ui.py — Streamlit web UI for the Binance Futures Testnet Trading Bot.
Run with: streamlit run ui.py
"""

import os
from datetime import datetime

import streamlit as st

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

LOG_FILE = os.path.join(os.path.dirname(__file__), "logs", "trading_bot.log")

# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Binance Futures Testnet Bot",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Cached resources — only initialised once per Streamlit session
# ---------------------------------------------------------------------------

@st.cache_resource
def get_client():
    """Initialise logger and BinanceClient once; reused across reruns."""
    setup_logger()
    return BinanceClient()


# ---------------------------------------------------------------------------
# Session state initialisation
# ---------------------------------------------------------------------------
if "order_history" not in st.session_state:
    st.session_state["order_history"] = []
if "last_result" not in st.session_state:
    st.session_state["last_result"] = None
if "last_error" not in st.session_state:
    st.session_state["last_error"] = None

# ---------------------------------------------------------------------------
# Sidebar — configuration status
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("## ⚙️ Configuration")
    api_key_present = bool(os.environ.get("BINANCE_API_KEY", "").strip())
    api_secret_present = bool(os.environ.get("BINANCE_API_SECRET", "").strip())
    if api_key_present and api_secret_present:
        st.success("🟢 API Keys Loaded")
    else:
        st.error("🔴 Missing API Keys")
        st.caption("Set BINANCE_API_KEY and BINANCE_API_SECRET in your `.env` file.")

    st.divider()
    st.markdown("**Environment:** Testnet")
    st.markdown("**Base URL:** `testnet.binancefuture.com`")

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
st.title("🤖 Binance Futures Testnet Trading Bot")
st.markdown("**USDT-M Futures | Testnet Environment**")
st.warning("⚠️ This bot operates on Binance Futures **TESTNET** only. No real funds are used.")

# ---------------------------------------------------------------------------
# Tabs
# ---------------------------------------------------------------------------
tab_order, tab_history, tab_logs = st.tabs(["📝 Place Order", "📊 Order History", "📄 Logs"])

# ===========================================================================
# TAB 1 — Place Order
# ===========================================================================
with tab_order:
    st.subheader("Order Form")

    col1, col2 = st.columns(2)

    with col1:
        symbol_input = st.text_input(
            "Symbol",
            value="BTCUSDT",
            placeholder="e.g. BTCUSDT",
            help="USDT-M futures pair, must end in USDT",
        )
        side_input = st.radio("Side", ["BUY", "SELL"], horizontal=True)
        order_type_input = st.selectbox("Order Type", ["MARKET", "LIMIT", "STOP"])

    with col2:
        quantity_input = st.number_input(
            "Quantity",
            min_value=0.001,
            value=0.001,
            step=0.001,
            format="%.3f",
            help="Order quantity in base asset units",
        )

        price_input = None
        stop_price_input = None

        if order_type_input in ("LIMIT", "STOP"):
            price_input = st.number_input(
                "Limit Price",
                min_value=0.01,
                value=None,
                step=0.01,
                format="%.2f",
                help="The limit execution price",
            )

        if order_type_input == "STOP":
            stop_price_input = st.number_input(
                "Stop Price (Trigger)",
                min_value=0.01,
                value=None,
                step=0.01,
                format="%.2f",
                help="The market price that triggers the order",
            )

    st.divider()
    place_btn = st.button("🚀 Place Order", type="primary", use_container_width=True)

    if place_btn:
        # Reset previous result/error
        st.session_state["last_result"] = None
        st.session_state["last_error"] = None

        # --- Client init ---
        try:
            client = get_client()
        except EnvironmentError as exc:
            st.session_state["last_error"] = str(exc)
            client = None

        if client is not None:
            # --- Validate ---
            try:
                symbol = validate_symbol(symbol_input)
                side = validate_side(side_input)
                order_type = validate_order_type(order_type_input)
                quantity = validate_quantity(quantity_input)
                price = validate_price(price_input) if price_input is not None else None
                stop_price = (
                    validate_stop_price(stop_price_input)
                    if stop_price_input is not None
                    else None
                )
                validate_order_params(order_type, price=price, stop_price=stop_price)
            except ValueError as exc:
                st.session_state["last_error"] = f"Validation error: {exc}"
                symbol = side = order_type = quantity = price = stop_price = None

            if symbol is not None:
                # --- Summary info box ---
                summary_lines = [
                    f"**Symbol:** {symbol}",
                    f"**Side:** {side}",
                    f"**Type:** {order_type}",
                    f"**Quantity:** {quantity}",
                ]
                if price is not None:
                    summary_lines.append(f"**Price:** {price:.2f}")
                if stop_price is not None:
                    summary_lines.append(f"**Stop Price:** {stop_price:.2f}")
                st.info("  \n".join(summary_lines))

                # --- Place order ---
                with st.spinner("Placing order on Binance Futures Testnet…"):
                    try:
                        if order_type == "MARKET":
                            result = place_market_order(client, symbol, side, quantity)
                        elif order_type == "LIMIT":
                            result = place_limit_order(client, symbol, side, quantity, price)
                        else:
                            result = place_stop_limit_order(
                                client, symbol, side, quantity, price, stop_price
                            )

                        st.session_state["last_result"] = result

                        # Append to history
                        st.session_state["order_history"].append(
                            {
                                "Timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                                "Symbol": result.get("symbol"),
                                "Side": result.get("side"),
                                "Type": result.get("type"),
                                "OrderId": result.get("orderId"),
                                "Status": result.get("status"),
                                "ExecutedQty": result.get("executedQty"),
                                "AvgPrice": result.get("avgPrice"),
                            }
                        )

                    except ValueError as exc:
                        st.session_state["last_error"] = f"Validation error: {exc}"
                    except BinanceAPIError as exc:
                        st.session_state["last_error"] = f"API Error {exc.code}: {exc.message}"
                    except Exception as exc:
                        st.session_state["last_error"] = f"Unexpected error: {exc}"

    # --- Show result / error ---
    if st.session_state.get("last_result"):
        st.success("✅ Order placed successfully!")
        st.json(st.session_state["last_result"])

    if st.session_state.get("last_error"):
        st.error(f"❌ {st.session_state['last_error']}")

# ===========================================================================
# TAB 2 — Order History
# ===========================================================================
with tab_history:
    st.subheader("Order History")
    history = st.session_state.get("order_history", [])
    if history:
        st.dataframe(history, use_container_width=True)
        if st.button("🗑️ Clear History"):
            st.session_state["order_history"] = []
            st.rerun()
    else:
        st.info("No orders placed yet in this session.")

# ===========================================================================
# TAB 3 — Logs
# ===========================================================================
with tab_logs:
    st.subheader("Log Viewer")
    col_refresh, _ = st.columns([1, 5])
    with col_refresh:
        refresh_btn = st.button("🔄 Refresh")

    if os.path.exists(LOG_FILE):
        try:
            with open(LOG_FILE, encoding="utf-8", errors="replace") as f:
                lines = f.readlines()
            last_100 = "".join(lines[-100:])
            st.code(last_100, language="text")
        except Exception as exc:
            st.error(f"Could not read log file: {exc}")
    else:
        st.info("Log file not found. It will be created after the first order is placed.")
