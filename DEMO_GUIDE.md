# StockSense 15-Minute Demo Guide

Live URL: https://stocksense-web-three.vercel.app  
Architecture: React 18 SPA + Flask REST API + Neon PostgreSQL deployed via Vercel Services (Beta on all plans).

---

## Quick Demo Flow (No Signup Required)

1. Open https://stocksense-web-three.vercel.app/login.
2. Click **Try Live Demo Portfolio**.
   - Calls `POST /api/auth/demo`.
   - Creates or reuses the sandboxed `demo_investor` user with an unguessable random bcrypt password hash.
   - Idempotently seeds **8 USD holdings across 5 sectors**, **13 trade logs (12 BUY, 1 SELL)**, and **4 watchlist targets** in Neon PostgreSQL.
   - Returns real JWT access and refresh tokens.
3. Walk through **Dashboard** (`/dashboard`, ~4 min):
   - Show summary KPIs: Current Value, Total Invested, Total P&L, Today's Change.
   - Toggle historical chart horizons (`1mo`, `3mo`, `6mo`, `1y`, `2y`).
   - Show **Sector Allocation** pie chart, **Top Performers**, and **Diversification Score** (A-D grade).
   - Point out the live/reference quote badge: live `yfinance` batch downloads run first, and if Yahoo Finance rate-limits shared serverless egress IPs, curated tickers transparently fall back to clearly labeled reference quotes so charts stay usable.
4. Walk through **Portfolio** (`/portfolio`, ~4 min):
   - Inspect exact weighted-average cost basis (`AAPL`, `MSFT`, `NVDA`, `AMZN` each have multi-tranche buys; `NVDA` includes a partial `SELL` of 2 shares at `$131.50`).
   - Execute a live `BUY` or `SELL` transaction against Neon PostgreSQL.
   - Show the persisted transaction audit trail.
5. Walk through **Watchlist** (`/watchlist`, ~2 min):
   - Review `GOOGL`, `META`, `COST`, `TSLA` target prices and alert thresholds.
6. Click **Reset Demo Data** in the sidebar (`POST /api/auth/demo/reset`).
   - Protected by `@jwt_required()` and restricted strictly to `demo_investor` (`403` for regular accounts).
   - Restores the clean seeded state for the next reviewer.

---

## Key Engineering Talking Points (Q&A)

- **Why weighted-average cost basis on BUY and quantity reduction on SELL?**  
  Avoids duplicating rows per symbol (`uq_user_symbol` unique constraint on `(user_id, symbol)`) while keeping full trade-by-trade audit history in `transactions`.
- **How does JWT refresh work on the frontend?**  
  `frontend/src/services/api.js` uses an Axios response interceptor with an `isRefreshing` flag and `failedQueue` so concurrent `401` responses trigger a single `POST /api/auth/refresh` call and replay cleanly.
- **Why does `stock_service.py` use `yf.download(..., period="5d")` instead of per-ticker `.info`?**  
  Batch OHLCV download fetches all holdings in one round-trip and accepts a strict timeout, dramatically cutting cold-start latency vs sequential `.info` scraping.
- **How is the demo user isolated from real users?**  
  Every portfolio, transaction, and watchlist query scopes by `user_id` extracted from the signed JWT. `POST /api/auth/demo/reset` checks `user.username == "demo_investor"` and rejects regular users with HTTP `403`.

## Honest Caveats

- Because shared serverless egress IPs are frequently rate-limited by Yahoo Finance, the dashboard falls back to a clearly marked static reference snapshot when live quotes fail.
- `demo_investor` is a shared sandbox account across visitors; changes are resettable in one click via **Reset Demo Data**.
