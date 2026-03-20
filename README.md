# Binance Futures Testnet Trading Bot

A Python bot that places **Market**, **Limit**, and **Stop-Limit** orders on the [Binance USDT-M Futures Testnet](https://testnet.binancefuture.com). Provides both a CLI and a Streamlit web UI. Uses direct REST calls with HMAC-SHA256 signing — no third-party Binance SDK.

---

## Prerequisites

- Python 3.10+
- A [Binance Futures Testnet](https://testnet.binancefuture.com) account
- API key and secret from the testnet dashboard

---

## Setup

```bash
git clone <repo>
cd binance_trading_bot

# Create and activate virtual environment
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
# source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure API credentials
copy .env.example .env   # Windows
# cp .env.example .env   # macOS/Linux
```

Edit `.env` and set your testnet credentials:

```
BINANCE_API_KEY=your_testnet_api_key_here
BINANCE_API_SECRET=your_testnet_api_secret_here
```

---

## CLI Usage

### Market order
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

### Limit order
```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 70000
```

### Stop-Limit order
```bash
python cli.py --symbol BTCUSDT --side BUY --type STOP --quantity 0.001 --price 65000 --stop-price 64500
```

### All arguments

| Argument | Required | Description |
|---|---|---|
| `--symbol` | ✅ | Trading pair, e.g. `BTCUSDT` |
| `--side` | ✅ | `BUY` or `SELL` |
| `--type` | ✅ | `MARKET`, `LIMIT`, or `STOP` |
| `--quantity` | ✅ | Order quantity |
| `--price` | LIMIT/STOP | Limit execution price |
| `--stop-price` | STOP only | Market trigger price |

---

## Streamlit Web UI

```bash
streamlit run ui.py
```

Opens at **http://localhost:8501** — three tabs:

- **📝 Place Order** — form with conditional price/stop-price fields
- **📊 Order History** — table of all orders placed in the current session
- **📄 Logs** — last 100 lines of `logs/trading_bot.log` with a refresh button

---

## Generating Sample Log Files

Run the included helper script — it places a MARKET BUY and a LIMIT SELL automatically and writes everything to `logs/trading_bot.log`:

```bash
python generate_logs.py
```

That's it. The log file will contain DEBUG-level raw request/response bodies and INFO-level order results for both orders. Submit `logs/trading_bot.log` alongside your source code.

> **Note:** The LIMIT order is placed at a price far above market (`150000`) so it stays open as `NEW` and never immediately fills — this is intentional to demonstrate a resting limit order in the logs.

---

## Directory Structure

```
binance_trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py           # Binance REST API wrapper + HMAC signing
│   ├── orders.py           # Order placement logic (all order types)
│   ├── validators.py       # Input validation — no API calls
│   └── logging_config.py  # Rotating file + console logger
├── cli.py                  # CLI entry point (argparse)
├── ui.py                   # Streamlit web UI entry point
├── logs/
│   └── trading_bot.log     # Auto-created on first run
├── .env                    # Your credentials (never commit)
├── .env.example            # Credential template
├── requirements.txt
└── README.md
```

---

## Assumptions

- All orders target **USDT-M Futures Testnet** only
- `timeInForce` is always `GTC` for Limit and Stop-Limit orders
- Symbol must end in `USDT` (format-only check in validators; live existence confirmed via `GET /fapi/v1/exchangeInfo`)
- The `.env` file must exist in the project root before running
- Quantity precision is validated by the Binance API (returns `-1111` if over maximum precision)

---

## Notes on Authentication

All signed requests use HMAC-SHA256 over a URL-encoded query string (`urllib.parse.urlencode`). Parameters are always sent as query string (`params=` in `requests`), never as a JSON body. This is the approach mandated by the Binance Futures REST API.
