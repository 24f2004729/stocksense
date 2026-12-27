# StockSense — Personal Portfolio Tracker & Analytics

[![Live on Vercel](https://img.shields.io/badge/Vercel-Live%20Demo-black?style=flat&logo=vercel&logoColor=white)](https://stocksense-web-three.vercel.app)

> **Live Demo:** [https://stocksense-web-three.vercel.app](https://stocksense-web-three.vercel.app) (React 18 frontend + Flask backend deployed via Vercel Services; connect PostgreSQL DATABASE_URL for persistence)

A full stack personal finance dashboard for tracking stock portfolios with real-time prices, P&L analytics, and interactive charts.

**Stack:** React + Flask + PostgreSQL + yfinance

---

## Features

| Feature | Details |
|---|---|
| **JWT Auth** | Register/login with access + refresh token rotation |
| **Portfolio** | Buy/sell stocks, weighted average buy price calculation |
| **Live Prices** | Real-time quotes via yfinance API with 5-min cache |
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
├── backend/                    ← Flask REST API
│   ├── app/
│   │   ├── models/models.py    ← SQLAlchemy ORM (User, Holding, Transaction, Watchlist)
│   │   ├── routes/             ← auth, portfolio, stocks, watchlist, analytics blueprints
│   │   └── services/           ← stock_service (yfinance), analytics_service (calculations)
│   ├── config.py               ← Dev/Prod/Test config classes
│   ├── run.py                  ← Entry point
│   └── requirements.txt
└── frontend/                   ← React SPA
    └── src/
        ├── context/AuthContext.jsx   ← JWT auth state (useReducer)
        ├── hooks/usePortfolio.js     ← Data fetching hooks
        ├── services/api.js           ← Axios + auto token refresh interceptor
        ├── pages/                    ← Dashboard, Portfolio, Watchlist, Auth
        └── components/Layout.jsx     ← Sidebar navigation shell
```

---

## Quick Start

### Backend
```bash
cd backend
pip install -r requirements.txt
# Set up PostgreSQL and update DATABASE_URL in config.py or .env
python run.py
```

### Frontend
```bash
cd frontend
npm install
npm start
```

Open **http://localhost:3000**

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/auth/register` | Create account |
| POST | `/api/auth/login` | Get tokens |
| GET  | `/api/portfolio/` | Holdings with live P&L |
| POST | `/api/portfolio/buy` | Record buy transaction |
| POST | `/api/portfolio/sell` | Record sell transaction |
| GET  | `/api/stocks/quote/:symbol` | Live price |
| GET  | `/api/stocks/history/:symbol` | Price history |
| GET  | `/api/analytics/summary` | Portfolio summary |
| GET  | `/api/analytics/sector-allocation` | Pie chart data |
| GET  | `/api/analytics/portfolio-history` | Line chart data |
| GET  | `/api/watchlist/` | Watchlist with live prices |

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

Built as a full stack portfolio project. React + Flask + PostgreSQL with real financial data via yfinance.
