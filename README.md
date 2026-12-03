# NSE Algo Trader — Browser-ready paper trading project

A learning-focused NSE swing-trading scanner with a React dashboard, Django REST API,
PostgreSQL support, Yahoo Finance historical-data adapter, technical indicators and
a virtual paper-trading account. No real broker orders are placed.

## Requirements
- GitHub Codespaces or another Linux development environment
- Python 3.11+
- Node.js 20+
- Docker (optional, for PostgreSQL)

## Quick start in GitHub Codespaces

1. Upload/extract this project into a GitHub repository named `nse-algo-trader`.
2. Open the repository in a Codespace.
3. In the terminal, run:

```bash
cp .env.example .env
docker compose up -d db
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 0.0.0.0:8000
```

4. Open a second terminal (`Terminal > New Terminal`):

```bash
cd frontend
npm install
npm run dev -- --host 0.0.0.0
```

5. Codespaces will show port 5173. Set its visibility to **Public** or **Private** as you prefer,
   then click **Open in Browser**. The React app proxies `/api` requests to Django on port 8000.
6. Keep both terminals running while using the app.

If Docker is unavailable, the backend automatically uses SQLite for development:
leave `DATABASE_URL` unset in `.env`, then run migrations.

## Included demo symbols
RELIANCE.NS, TCS.NS, INFY.NS, HDFCBANK.NS, ICICIBANK.NS

Yahoo Finance data may be delayed, incomplete, adjusted, unavailable or subject to provider terms.
This is not an official NSE feed. The app is for education and paper trading only.

## Strategy notes
The scanner calculates RSI(14), MACD(12,26,9), 20-session rolling support/resistance,
a simple breakout flag and a basic HH/HL trend proxy. Signals are rule-based examples,
not recommendations or predictions. Validate with a proper backtest before relying on them.

## Paper trading
Starting virtual cash: ₹100,000. The API allows one open position per symbol. A BUY signal
can open a virtual position using 1% account risk and a maximum 20% cash allocation.
A SELL signal closes it. Stop/target checks use the latest daily candle and assume stop
is hit first if both stop and target are crossed. Costs, taxes, slippage, gaps, corporate
actions and realistic intraday order sequencing are not fully modelled.

## API endpoints
- `GET /api/health/`
- `GET /api/scan/`
- `GET /api/account/`
- `GET /api/trades/`
- `POST /api/paper/run/` — scan demo symbols and simulate virtual trades

## Important
This project does not connect to a broker and cannot place live orders. Check current SEBI,
NSE and broker requirements before any future live-trading integration. Never enter API
keys or broker credentials into this demo.
