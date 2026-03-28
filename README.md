# NEXUS — Binance Futures Testnet Trading Bot

A clean, production-quality CLI trading bot for **Binance USDT-M Futures Testnet**, built with Python 3.x. Places Market and Limit orders with full input validation, pre-flight safety checks, structured logging, and meaningful error handling.

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Direct HMAC-signed REST API layer
│   ├── orders.py          # Business logic — validate → preflight → place → poll
│   ├── validators.py      # Input validation (symbol, side, type, qty, price)
│   ├── preflight.py       # Pre-order checks: notional, margin, leverage
│   ├── logging_config.py  # Rotating file logger + console handler
│   └── utils.py           # Output formatting, safe_float helper
├── config/
│   ├── __init__.py
│   └── settings.py        # Loads API keys from .env
├── logs/
│   └── trading_bot.log    # Auto-created on first run
├── tests/
│   ├── __init__.py
│   └── test_orders.py     # Unit tests (validators + mocked order flow)
├── .env                   # Your API credentials (never commit this)
├── .gitignore
├── cli.py                 # argparse CLI entry point
├── run.py                 # App entry point → calls cli.main()
└── requirements.txt
```

---

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/your-username/trading_bot.git
cd trading_bot
```

### 2. Create and activate a virtual environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Get Binance Futures Testnet credentials

1. Visit [testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in with your GitHub account
3. Click **"API Key"** in the top-right menu
4. Generate a new API Key + Secret
5. Click **"Get Started"** on the dashboard to receive **10,000 USDT** testnet funds

### 5. Configure your `.env` file

Create a `.env` file in the project root:

```env
API_KEY=your_testnet_api_key_here
API_SECRET=your_testnet_api_secret_here
```

> ⚠️ Never commit your `.env` file. It is already listed in `.gitignore`.

---

## How to Run

All commands are run from the `trading_bot/` root directory.

### Place a MARKET order

```bash
python run.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

### Place a LIMIT order

```bash
python run.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 1.5 --price 2000
```

### Full CLI reference

```
usage: trading_bot [-h] --symbol SYMBOL --side {BUY,SELL} --type {MARKET,LIMIT}
                   --quantity QUANTITY [--price PRICE]

arguments:
  --symbol    Trading pair symbol, e.g. BTCUSDT
  --side      BUY or SELL
  --type      MARKET or LIMIT
  --quantity  Order quantity (positive float)
  --price     Limit price in USDT — required for LIMIT orders, ignored for MARKET
```

---

## Example Output

### Successful MARKET order

```
===== ORDER SUMMARY =====
Symbol   : BTCUSDT
Side     : BUY
Type     : MARKET
Quantity : 0.01
=========================

===== RESPONSE =====
Order ID     : 13001997036
Status       : FILLED
Executed Qty : 0.01
Avg Price    : 66279.6
=====================
```

### Successful LIMIT order

```
===== ORDER SUMMARY =====
Symbol   : ETHUSDT
Side     : SELL
Type     : LIMIT
Quantity : 1.5
Price    : 2000.0
=========================

===== RESPONSE =====
Order ID     : 8622817722
Status       : NEW
Executed Qty : 0.0
Avg Price    : 0.0
=====================
```

> ℹ️ `Status: NEW` is correct for a LIMIT order — it means the order is live on the book, waiting to be filled at your target price.

### Validation error

```
[INPUT ERROR] Price is required for LIMIT orders.
```

### Pre-flight error (insufficient notional)

```
[PRE-FLIGHT FAILED]
Order notional $84.20 is below the minimum $100 USDT.
  → At current price $84,200.00, minimum quantity for BTCUSDT is ~0.001188
```

### Pre-flight error (insufficient margin)

```
[PRE-FLIGHT FAILED]
Insufficient margin.
  → Required : $420.00 USDT  (at 20x leverage)
  → Available: $0.00 USDT
  → Reduce quantity or increase leverage.
```

---

## How It Works

### Order flow

```
CLI args
  → validate_all()         # validators.py — symbol, side, type, qty, price
  → run_preflight_checks() # preflight.py  — notional ≥ $100, margin check
  → place_market_order()   # client.py     — HMAC-signed POST /fapi/v1/order
  → _poll_until_filled()   # orders.py     — polls status until FILLED/TERMINAL
  → format_order_output()  # utils.py      — prints clean summary
```

### Architecture

| Layer | File | Responsibility |
|---|---|---|
| Entry point | `run.py` | Calls `cli.main()` |
| CLI | `cli.py` | Parses args, prints output, handles errors |
| Business logic | `bot/orders.py` | Orchestrates validate → preflight → execute → poll |
| Validation | `bot/validators.py` | All input guards, raises `ValueError` with clear messages |
| Pre-flight | `bot/preflight.py` | Live checks: notional minimum, balance, leverage |
| API client | `bot/client.py` | Raw HMAC-SHA256 signed REST calls, no library misrouting |
| Config | `config/settings.py` | `.env` loading, exposes `API_KEY` / `API_SECRET` |
| Utilities | `bot/utils.py` | `format_order_output()`, `format_order_summary()`, `safe_float()` |
| Logging | `bot/logging_config.py` | Rotating file log (5MB × 3 backups) + console errors |

### Why direct REST instead of python-binance?

The `python-binance` library's `testnet=True` flag routes to the **Spot testnet** (`testnet.binance.vision`), not the **Futures testnet** (`testnet.binancefuture.com`). This bot uses raw `requests` with HMAC-SHA256 signing to target the correct endpoint directly, eliminating misrouting entirely.

---

## Logging

All API requests, responses, and errors are logged to `logs/trading_bot.log`:

```
2026-03-28 17:08:04 | INFO  | bot.client | REQUEST  | method=place_market_order | params={'symbol': 'BTCUSDT', 'side': 'BUY', 'quantity': 0.01}
2026-03-28 17:08:04 | INFO  | bot.client | RESPONSE | method=place_market_order | {'orderId': 13001997036, 'status': 'NEW', ...}
2026-03-28 17:08:05 | INFO  | bot.orders | Order placed successfully | result={'order_id': 13001997036, 'status': 'FILLED', ...}
```

Log format: `timestamp | level | module | message`

The log file rotates automatically at 5 MB, keeping 3 backups (`trading_bot.log.1`, `.2`, `.3`).

---

## Running Tests

```bash
pytest tests/ -v
```

Tests cover:

- All validators (symbol, side, type, quantity, price)
- Structured response parsing
- MARKET and LIMIT order flows (mocked client)
- API exception propagation
- Invalid input rejection

---

## Requirements

```
requests==2.31.0
python-dotenv==1.0.1
python-binance==1.0.19
```

Install with:

```bash
pip install -r requirements.txt
```

---

## Assumptions

- **Testnet only** — this bot is configured exclusively for `testnet.binancefuture.com`. Do not use real API keys.
- **USDT-M Futures** — all symbols are USDT-margined perpetual contracts.
- **Minimum notional** — Binance enforces a $100 USDT minimum order value. The pre-flight check catches this before submission.
- **Market order polling** — after placing a MARKET order, the bot polls `/fapi/v1/order` up to 8 times (500ms apart) to retrieve the final `FILLED` status and average execution price. LIMIT orders skip polling since `NEW` is their expected initial state.
- **Leverage** — uses whatever leverage is currently set on your testnet account. Adjust it directly on [testnet.binancefuture.com](https://testnet.binancefuture.com) before running orders.
- **Single position mode** — assumes the account is in One-Way (not Hedge) position mode.

---

## Security Notes

- API keys are loaded exclusively from `.env` — never hardcoded
- `.env` is in `.gitignore` and should never be committed
- The bot only accesses the Futures Testnet — no real funds are involved

---

## License

MIT