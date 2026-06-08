# Binance Futures Testnet Trading Bot

A production-quality Python CLI application that places **MARKET**, **LIMIT**, and **STOP\_LIMIT** orders on the **Binance Futures Testnet (USDT-M)** using the `python-binance` library.

> **⚠️ Testnet Only** — This bot connects to the Binance Futures Testnet (`https://testnet.binancefuture.com`). All trades use **fake money** with **zero financial risk**.

---

## Prerequisites

| Requirement     | Version   |
|-----------------|-----------|
| Python          | 3.10+     |
| pip             | Latest    |
| Binance Testnet | Account   |

---

## Installation

```bash
# 1. Clone the repository
git clone <your-repo-url>
cd trading_bot

# 2. (Recommended) Create a virtual environment
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set up your environment variables
cp .env.example .env
# Then open .env and paste your testnet API keys (see below)
```

---

## How to Get Binance Testnet API Keys

1. Go to [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in with your GitHub account (or create a testnet account)
3. Click on **API Key** in the bottom-left panel
4. Click **Generate HMAC_SHA256 Key**
5. Copy the **API Key** and **Secret Key**
6. Paste them into your `.env` file:

```env
BINANCE_API_KEY=your_actual_api_key_here
BINANCE_API_SECRET=your_actual_secret_key_here
```

---

## 🔒 Security Note

| File           | Committed? | Purpose                                    |
|----------------|:----------:|--------------------------------------------|
| `.env`         |     ❌     | Contains real API keys — **NEVER commit**   |
| `.env.example` |     ✅     | Template with placeholder values            |
| `.gitignore`   |     ✅     | Ensures `.env` is excluded from Git         |

- The `.env` file is listed in `.gitignore` and **must never appear in git history**.
- If `.env` is accidentally committed, your API keys are compromised — **regenerate them immediately** from the testnet dashboard.
- API keys are **never logged** in plaintext — only masked fragments appear in debug output.

---

## Usage

### Market Order (Buy)

```bash
python cli.py place-order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

**Expected Output:**
```
────────────────────────────────────────
         --- Order Request ---
────────────────────────────────────────
  Symbol   : BTCUSDT
  Side     : BUY
  Type     : MARKET
  Quantity : 0.01
────────────────────────────────────────

────────────────────────────────────────
         --- Order Response ---
────────────────────────────────────────
  Order ID     : 14510250721
  Status       : NEW
  Executed Qty : 0.0000
  Avg Price    : 0
────────────────────────────────────────

[OK] Order placed successfully
```

### Limit Order (Sell)

```bash
python cli.py place-order --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.1 --price 3500.00
```

### Stop-Limit Order (Buy)

```bash
python cli.py place-order --symbol BTCUSDT --side BUY --type STOP_LIMIT --quantity 0.01 --price 67000 --stop-price 66500
```

### Help

```bash
python cli.py --help
python cli.py place-order --help
```

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py          # Package init
│   ├── client.py            # Initialises python-binance Client for testnet
│   ├── orders.py            # place_market_order(), place_limit_order(), place_stop_limit_order()
│   ├── validators.py        # Validates symbol, side, type, qty, price, stop_price
│   └── logging_config.py    # Sets up RotatingFileHandler → logs/trading_bot.log
├── cli.py                   # argparse entry point — parses args, calls validators + orders
├── .env                     # API keys (gitignored — NEVER commit)
├── .env.example             # Safe template with placeholder values
├── .gitignore               # Secrets + cache + IDE + OS exclusions
├── README.md                # This file
├── requirements.txt         # Pinned dependencies
└── logs/
    └── trading_bot.log      # Auto-created on first run
```

---

## Logging

### Log File Location

```
logs/trading_bot.log
```

### What Gets Logged

| Level   | Handler | Content                                              |
|---------|---------|------------------------------------------------------|
| DEBUG   | File    | Full request payloads, raw API responses              |
| INFO    | Both    | Order success summaries (orderId, status)             |
| WARNING | Both    | Non-critical issues                                   |
| ERROR   | Both    | API errors, validation failures, network issues       |

### Log Format

```
[2025-01-15 10:30:45] [INFO] [orders] — [SUCCESS] MARKET BUY 0.01 BTCUSDT — orderId=123456789, status=FILLED
```

### Log Rotation

- **Max file size:** 5 MB
- **Backup count:** 3 (rotated files: `trading_bot.log.1`, `.2`, `.3`)
- Rotated backup logs are excluded from Git via `.gitignore`

### Security

- API keys and secrets are **never logged in plaintext**
- The `_redact_keys()` function in `orders.py` scrubs sensitive values before logging
- Only masked key fragments (first 4 + last 4 characters) appear in debug output

---

## Error Handling

| Error Type                 | Behaviour                                             |
|---------------------------|-------------------------------------------------------|
| `ValueError` (validation) | Red error message, exit code 1                        |
| Missing `.env` / bad keys | Setup instructions displayed, exit code 1             |
| `BinanceAPIException`     | Error code + message logged, user-friendly output     |
| `BinanceOrderException`   | Order-specific error logged                           |
| `ConnectionError`         | "Network error — check connection" message            |
| `Timeout`                 | "Request timed out" message                           |
| Unexpected errors         | Full traceback logged (file), clean message (console) |

---

## Assumptions & Limitations

1. **Testnet only** — This bot is designed exclusively for the Binance Futures Testnet. Do not use with real (mainnet) credentials.
2. **Minimum quantities** — The testnet may enforce minimum order quantities that differ from production (e.g., BTC min qty = 0.001).
3. **Rate limits** — The testnet has rate limits. Avoid rapid successive order placements.
4. **GTC orders** — All LIMIT and STOP\_LIMIT orders use `timeInForce=GTC` (Good Till Cancelled).
5. **STOP\_LIMIT mapping** — The CLI accepts `STOP_LIMIT` as the user-friendly name, which maps to Binance Futures API type `STOP` internally.
6. **No cancellation support** — This version only places orders; cancel/modify functionality is not included.
7. **Single-threaded** — The CLI processes one order per invocation.

---

## Dependencies

| Package        | Purpose                                              |
|----------------|------------------------------------------------------|
| python-binance | Official Binance SDK — REST + WebSocket, HMAC signing |
| python-dotenv  | Loads API keys from `.env`                            |
| colorama       | Cross-platform terminal colors                        |

---

## License

This project is for educational and testing purposes only.
