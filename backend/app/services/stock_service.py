# =============================================================================
#  stocksense / backend / app / services / stock_service.py
#  ---------------------------------------------------------------------------
#  Stock Data Service
#  ---------------------------------------------------------------------------
#  All yfinance API calls are centralised here. No route file ever imports
#  yfinance directly - everything goes through this service layer.
#
#  Features:
#    - In-memory cache with TTL to avoid hammering the API
#    - Fast live lookup via yfinance with graceful fallback to clearly tagged
#      reference quotes for curated demo tickers when Yahoo rate-limits IPs
#    - Deterministic reference OHLCV history when Yahoo history is unavailable
# =============================================================================

from datetime import datetime, timedelta, timezone
import logging
import math
import time
from typing import Optional

import yfinance as yf

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Simple in-memory cache: {cache_key: (timestamp, data)}
# ---------------------------------------------------------------------------
_cache: dict = {}
CACHE_TTL = 300  # 5 minutes

# Clearly labeled static snapshot used ONLY when yfinance fails or rate-limits
# on serverless egress IPs for the curated demo/watchlist symbols.
REFERENCE_QUOTES: dict[str, dict] = {
    "AAPL":  {"price": 227.45, "change": 1.84,  "change_pct": 0.82,  "company_name": "Apple Inc.",                "sector": "Technology"},
    "MSFT":  {"price": 438.20, "change": 3.15,  "change_pct": 0.72,  "company_name": "Microsoft Corporation",     "sector": "Technology"},
    "NVDA":  {"price": 134.80, "change": 2.90,  "change_pct": 2.20,  "company_name": "NVIDIA Corporation",        "sector": "Technology"},
    "JPM":   {"price": 229.60, "change": -1.10, "change_pct": -0.48, "company_name": "JPMorgan Chase & Co.",      "sector": "Financial Services"},
    "V":     {"price": 308.40, "change": 1.25,  "change_pct": 0.41,  "company_name": "Visa Inc.",                 "sector": "Financial Services"},
    "JNJ":   {"price": 154.30, "change": -0.65, "change_pct": -0.42, "company_name": "Johnson & Johnson",         "sector": "Healthcare"},
    "AMZN":  {"price": 206.75, "change": 2.40,  "change_pct": 1.17,  "company_name": "Amazon.com Inc.",           "sector": "Consumer Cyclical"},
    "XOM":   {"price": 117.90, "change": 0.55,  "change_pct": 0.47,  "company_name": "Exxon Mobil Corporation",   "sector": "Energy"},
    "GOOGL": {"price": 176.25, "change": 1.45,  "change_pct": 0.83,  "company_name": "Alphabet Inc.",             "sector": "Communication Services"},
    "META":  {"price": 564.10, "change": -3.20, "change_pct": -0.56, "company_name": "Meta Platforms Inc.",       "sector": "Communication Services"},
    "COST":  {"price": 892.50, "change": 4.10,  "change_pct": 0.46,  "company_name": "Costco Wholesale Corp.",    "sector": "Consumer Defensive"},
    "TSLA":  {"price": 258.30, "change": -4.60, "change_pct": -1.75, "company_name": "Tesla Inc.",                "sector": "Consumer Cyclical"},
}

_PERIOD_DAYS = {
    "1mo": 30,
    "3mo": 90,
    "6mo": 180,
    "1y": 365,
    "2y": 730,
    "5y": 1825,
}


def _get_cached(key: str) -> Optional[dict]:
    if key in _cache:
        ts, data = _cache[key]
        if time.time() - ts < CACHE_TTL:
            return data
        del _cache[key]
    return None


def _set_cached(key: str, data):
    _cache[key] = (time.time(), data)


def _reference_quote(symbol: str) -> Optional[dict]:
    sym = symbol.upper()
    ref = REFERENCE_QUOTES.get(sym)
    if not ref:
        return None
    return {
        "symbol": sym,
        **ref,
        "currency": "USD",
        "is_reference": True,
    }


def _reference_history(symbol: str, period: str = "1y") -> Optional[list]:
    """Deterministic smooth price series anchored to REFERENCE_QUOTES[symbol]."""
    sym = symbol.upper()
    ref = REFERENCE_QUOTES.get(sym)
    if not ref:
        return None

    days = _PERIOD_DAYS.get(period, 365)
    target = ref["price"]
    seed = sum(ord(ch) for ch in sym)
    end_date = datetime.now(timezone.utc).date()

    # Step across weekday points ending at target reference price
    points = []
    cur = end_date - timedelta(days=days)
    while cur <= end_date:
        if cur.weekday() < 5:
            points.append(cur)
        cur += timedelta(days=1)

    if not points:
        return None

    n = len(points)
    drift = 0.24 if period in ("1y", "2y", "5y") else 0.08
    data = []
    for idx, d in enumerate(points):
        t = idx / max(1, n - 1)
        wave = (
            0.035 * math.sin(2.0 * math.pi * (t * 2.5 + (seed % 7) * 0.13))
            + 0.018 * math.cos(2.0 * math.pi * (t * 6.0 + (seed % 5) * 0.21))
        )
        # Ensure final point matches reference price cleanly
        factor = 1.0 if idx == n - 1 else (1.0 - drift * (1.0 - t)) * (1.0 + wave * (1.0 - t * 0.85))
        close = round(max(1.0, target * factor), 2)
        data.append({
            "date": d.strftime("%Y-%m-%d"),
            "open": round(close * 0.996, 2),
            "high": round(close * 1.008, 2),
            "low": round(close * 0.991, 2),
            "close": close,
            "volume": 10_000_000 + (seed * 13_700) + (idx * 25_000),
            "is_reference": True,
        })
    return data


# =============================================================================
#  Public service functions
# =============================================================================

def get_current_price(symbol: str) -> Optional[dict]:
    """Fetch the latest price and basic info for a single stock symbol."""
    cache_key = f"price:{symbol.upper()}"
    cached = _get_cached(cache_key)
    if cached:
        return cached

    try:
        ticker = yf.Ticker(symbol.upper())
        info = ticker.info

        if not info or ("regularMarketPrice" not in info and "currentPrice" not in info):
            logger.warning(f"No price data for symbol: {symbol}")
            return _reference_quote(symbol)

        price = info.get("currentPrice") or info.get("regularMarketPrice") or 0
        if not price:
            return _reference_quote(symbol)
        prev = info.get("previousClose") or price
        change = round(price - prev, 2)
        change_pct = round((change / prev * 100), 2) if prev else 0

        result = {
            "symbol": symbol.upper(),
            "price": round(price, 2),
            "change": change,
            "change_pct": change_pct,
            "volume": info.get("volume", 0),
            "market_cap": info.get("marketCap", 0),
            "pe_ratio": info.get("trailingPE", None),
            "week_52_high": info.get("fiftyTwoWeekHigh", None),
            "week_52_low": info.get("fiftyTwoWeekLow", None),
            "company_name": info.get("longName") or info.get("shortName", symbol),
            "sector": info.get("sector", "Unknown"),
            "currency": info.get("currency", "USD"),
            "is_reference": False,
        }

        _set_cached(cache_key, result)
        return result

    except Exception as exc:
        logger.error(f"Error fetching price for {symbol}: {exc}")
        return _reference_quote(symbol)


def get_batch_prices(symbols: list[str]) -> dict[str, Optional[dict]]:
    """
    Fetch current prices for multiple symbols efficiently.
    Uses fast yfinance batch history lookup first (avoiding slow per-ticker .info calls),
    falling back to REFERENCE_QUOTES only when Yahoo rate-limits or returns no price.
    """
    results: dict[str, Optional[dict]] = {}
    to_fetch: list[str] = []

    for symbol in symbols:
        sym = symbol.upper()
        cached = _get_cached(f"price:{sym}")
        if cached:
            results[sym] = cached
        elif sym not in to_fetch:
            to_fetch.append(sym)

    if not to_fetch:
        return results

    try:
        df = yf.download(
            tickers=" ".join(to_fetch),
            period="5d",
            interval="1d",
            group_by="ticker",
            auto_adjust=False,
            progress=False,
            timeout=5,
            threads=True,
        )

        for sym in to_fetch:
            try:
                if df is None or df.empty:
                    raise ValueError("Empty batch download")

                if len(to_fetch) == 1:
                    closes = df["Close"].dropna()
                else:
                    closes = df[sym]["Close"].dropna()

                if closes.empty:
                    raise ValueError("No close series")

                price = float(closes.iloc[-1])
                prev = float(closes.iloc[-2]) if len(closes) >= 2 else price
                if price <= 0:
                    raise ValueError("Non-positive price")

                change = round(price - prev, 2)
                change_pct = round((change / prev * 100), 2) if prev else 0
                meta = REFERENCE_QUOTES.get(sym, {})

                data = {
                    "symbol": sym,
                    "price": round(price, 2),
                    "change": change,
                    "change_pct": change_pct,
                    "company_name": meta.get("company_name", sym),
                    "sector": meta.get("sector", "Unknown"),
                    "is_reference": False,
                }
                results[sym] = data
                _set_cached(f"price:{sym}", data)
            except Exception as exc:
                logger.warning(f"Batch fetch fallback for {sym}: {exc}")
                fallback = _reference_quote(sym)
                results[sym] = fallback
                if fallback:
                    _set_cached(f"price:{sym}", fallback)

    except Exception as exc:
        logger.error(f"Batch price fetch failed: {exc}")
        for sym in to_fetch:
            fallback = _reference_quote(sym)
            results[sym] = fallback
            if fallback:
                _set_cached(f"price:{sym}", fallback)

    return results


def get_price_history(symbol: str, period: str = "1y", interval: str = "1d") -> Optional[list]:
    """Fetch historical OHLCV data for charting with graceful reference fallback."""
    sym = symbol.upper()
    cache_key = f"history:{sym}:{period}:{interval}"
    cached = _get_cached(cache_key)
    if cached:
        return cached

    try:
        ticker = yf.Ticker(sym)
        hist = ticker.history(period=period, interval=interval, timeout=5)

        if hist.empty:
            fallback = _reference_history(sym, period)
            if fallback:
                _set_cached(cache_key, fallback)
            return fallback

        data = []
        for date, row in hist.iterrows():
            data.append({
                "date": date.strftime("%Y-%m-%d"),
                "open": round(float(row["Open"]), 2),
                "high": round(float(row["High"]), 2),
                "low": round(float(row["Low"]), 2),
                "close": round(float(row["Close"]), 2),
                "volume": int(row["Volume"]),
                "is_reference": False,
            })

        _set_cached(cache_key, data)
        return data

    except Exception as exc:
        logger.error(f"Error fetching history for {sym}: {exc}")
        fallback = _reference_history(sym, period)
        if fallback:
            _set_cached(cache_key, fallback)
        return fallback


def get_company_info(symbol: str) -> Optional[dict]:
    """Fetch detailed company information for the stock detail page."""
    cache_key = f"info:{symbol.upper()}"
    cached = _get_cached(cache_key)
    if cached:
        return cached

    try:
        ticker = yf.Ticker(symbol.upper())
        info = ticker.info

        if not info:
            return None

        result = {
            "symbol": symbol.upper(),
            "company_name": info.get("longName", symbol),
            "sector": info.get("sector", "Unknown"),
            "industry": info.get("industry", "Unknown"),
            "description": info.get("longBusinessSummary", ""),
            "website": info.get("website", ""),
            "employees": info.get("fullTimeEmployees", None),
            "market_cap": info.get("marketCap", None),
            "pe_ratio": info.get("trailingPE", None),
            "eps": info.get("trailingEps", None),
            "dividend_yield": info.get("dividendYield", None),
            "beta": info.get("beta", None),
            "week_52_high": info.get("fiftyTwoWeekHigh", None),
            "week_52_low": info.get("fiftyTwoWeekLow", None),
            "avg_volume": info.get("averageVolume", None),
            "analyst_rating": info.get("recommendationKey", None),
            "target_price": info.get("targetMeanPrice", None),
        }

        _set_cached(cache_key, result)
        return result

    except Exception as exc:
        logger.error(f"Error fetching company info for {symbol}: {exc}")
        return None


def search_symbols(query: str) -> list[dict]:
    """Search for stock symbols matching a query string."""
    if not query or len(query) < 1:
        return []

    sym = query.upper()
    if sym in REFERENCE_QUOTES:
        meta = REFERENCE_QUOTES[sym]
        return [{
            "symbol": sym,
            "company_name": meta["company_name"],
            "sector": meta["sector"],
            "exchange": "US",
        }]

    try:
        ticker = yf.Ticker(sym)
        info = ticker.info
        if info and ("longName" in info or "shortName" in info):
            return [{
                "symbol": sym,
                "company_name": info.get("longName") or info.get("shortName", query),
                "sector": info.get("sector", "Unknown"),
                "exchange": info.get("exchange", ""),
            }]
        return []
    except Exception:
        return []
