# StockSense - Personal Portfolio Tracker & Analytics

[![Live on Vercel](https://img.shields.io/badge/Vercel-Live%20Demo-black?style=flat&logo=vercel&logoColor=white)](https://stocksense-web-three.vercel.app)

> **Live Demo:** [https://stocksense-web-three.vercel.app](https://stocksense-web-three.vercel.app)  
> React 18 frontend + Flask REST API + **Neon PostgreSQL**, deployed via Vercel Services (Beta on all plans).  
> Click **Try Live Demo Portfolio** on `/login` for instant zero-signup access to 8 USD holdings, 5 sectors, 13 trade logs, and 4 watchlist targets. See [DEMO_GUIDE.md](DEMO_GUIDE.md) for a 15-minute walkthrough script.

A full-stack personal finance dashboard for tracking stock portfolios with live/fallback quotes, weighted-average P&L analytics, and interactive charts.

**Stack:** React 18 + Flask + Neon PostgreSQL + yfinance

---

## Features

| Feature | Details |
|---|---|
| **1-Click Demo Mode** | Instant sandboxed `demo_investor` login (`POST /api/auth/demo`) + sidebar **Reset Demo Data** |
| **JWT Auth** | Register/login with access + refresh token rotation and queued auto-refresh |
| **Portfolio** | Buy/sell stocks with weighted-average buy price calculation |
| **Live Quotes** | Batch quotes via yfinance with 5-min cache and transparently labeled reference fallback |
| **P&L Analytics** | Unrealised gain/loss per holding and portfolio-wide |
| **Charts** | Portfolio value history (area), sector allocation (pie) |
| **Top Performers** | Best/worst holdings by % return |
| **Diversification Score** | A/B/C/D grade based on holdings, sectors, concentration |
| **Watchlist** | Track stocks with target buy price alerts |
| **Transaction History** | Full audit trail of all buy/sell operations |

---

## Architecture

```
stocksense/
├── backend/                    <- Flask REST API
│   ├── app/
│   │   ├── models/models.py    <- SQLAlchemy ORM (User, Holding, Transaction, Watchlist)
│   │   ├── routes/             <- auth (+ /demo), portfolio, stocks, watchlist, analytics
│   │   └── services/           <- stock_service (yfinance + fallback), analytics_service
│   ├── config.py               <- Dev/Prod/Test config classes
│   ├── run.py                  <- Entry point
│   └── requirements.txt
├── frontend/                   <- React SPA
│   └── src/
│       ├── context/AuthContext.jsx   <- JWT auth + demoLogin/resetDemo
│       ├── hooks/usePortfolio.js     <- Data fetching hooks
│       ├── services/api.js           <- Axios + auto token refresh queue
│       ├── pages/                    <- Dashboard, Portfolio, Watchlist, Auth
│       └── components/Layout.jsx     <- Sidebar shell + Demo Reset button
└── DEMO_GUIDE.md               <- 15-minute interview walkthrough & Q&A
```

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/auth/demo` | Instant sandbox demo session (idempotent seeding) |
| POST | `/api/auth/demo/reset` | Reset demo sandbox portfolio (`403` for non-demo users) |
| POST | `/api/auth/register` | Create account |
| POST | `/api/auth/login` | Get access + refresh tokens |
| GET  | `/api/portfolio/` | Holdings with P&L and quote source indicator |
| POST | `/api/portfolio/buy` | Record buy transaction |
| POST | `/api/portfolio/sell` | Record sell transaction |
| GET  | `/api/stocks/quote/:symbol` | Live or reference price |
| GET  | `/api/stocks/history/:symbol` | Price history |
| GET  | `/api/analytics/summary` | Portfolio summary |
| GET  | `/api/analytics/sector-allocation` | Pie chart data |
| GET  | `/api/analytics/portfolio-history` | Area chart data |
| GET  | `/api/watchlist/` | Watchlist with prices |

---

## Local Quick Start

```bash
# Backend
cd backend
pip install -r requirements.txt
# Set DATABASE_URL, SECRET_KEY, JWT_SECRET_KEY in .env
python run.py

# Frontend
cd frontend
npm install
npm start
```

Open **http://localhost:3000**

---

## Environment Variables

```env
# backend/.env
DATABASE_URL=postgresql://postgres:password@localhost:5432/stocksense
SECRET_KEY=your-secret-key
JWT_SECRET_KEY=your-jwt-secret
FLASK_ENV=development

# frontend/.env
REACT_APP_API_URL=http://localhost:5000/api
```

---

## Author

Built as a full-stack portfolio project by [Ojas Komal Barhate](https://github.com/24f2004729). React + Flask + Neon PostgreSQL.
