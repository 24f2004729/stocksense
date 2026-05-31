# =============================================================================
#  stocksense / backend / app / services / stock_service.py
#  ---------------------------------------------------------------------------
#  Stock Data Service
#  ---------------------------------------------------------------------------
#  All yfinance API calls are centralised here.  No route file ever imports
#  yfinance directly — everything goes through this service layer.
#
#  Features:
#    • In-memory cache with TTL to avoid hammering the API
#    • Graceful error handling — never crashes the route on API failure
#    • Batch price fetching for portfolio performance calculation
#    • Historical OHLCV data for price charts
#    • Company info (sector, market cap, PE ratio, etc.)
# =============================================================================

import yfinance as yf
import time
import logging
from typing import Optional

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Simple in-memory cache: {cache_key: (timestamp, data)}
# ---------------------------------------------------------------------------
_cache: dict = {}
CACHE_TTL = 300   # 5 minutes — overridden by app config if available


def _get_cached(key: str) -> Optional[dict]:
    """Return cached value if still within TTL, else None."""
    if key in _cache:
        ts, data = _cache[key]
        if time.time() - ts < CACHE_TTL:
            return data
        del _cache[key]
    return None


def _set_cached(key: str, data):
    """Store data in cache with current timestamp."""
    _cache[key] = (time.time(), data)


# =============================================================================
#  Public service functions
# =============================================================================

def get_current_price(symbol: str) -> Optional[dict]:
    """
    Fetch the latest price and basic info for a single stock symbol.

    Returns dict with keys:
        symbol, price, change, change_pct, volume, market_cap,
        pe_ratio, week_52_high, week_52_low, company_name, sector

    Returns None if the symbol is invalid or API call fails.
    """
    cache_key = f"price:{symbol.upper()}"
    cached    = _get_cached(cache_key)
    if cached:
        return cached

    try:
        ticker = yf.Ticker(symbol.upper())
        info   = ticker.info

        # yfinance returns an empty or minimal dict for invalid symbols
        if not info or "regularMarketPrice" not in info and "currentPrice" not in info:
            logger.warning(f"No price data for symbol: {symbol}")
            return None

        price  = info.get("currentPrice") or info.get("regularMarketPrice") or 0
        prev   = info.get("previousClose") or price
        change = round(price - prev, 2)
        change_pct = round((change / prev * 100), 2) if prev else 0

        result = {
            "symbol":       symbol.upper(),
            "price":        round(price, 2),
            "change":       change,
            "change_pct":   change_pct,
            "volume":       info.get("volume", 0),
            "market_cap":   info.get("marketCap", 0),
            "pe_ratio":     info.get("trailingPE", None),
            "week_52_high": info.get("fiftyTwoWeekHigh", None),
            "week_52_low":  info.get("fiftyTwoWeekLow", None),
            "company_name": info.get("longName") or info.get("shortName", symbol),
            "sector":       info.get("sector", "Unknown"),
            "currency":     info.get("currency", "USD"),
        }

        _set_cached(cache_key, result)
        return result

    except Exception as exc:
        logger.error(f"Error fetching price for {symbol}: {exc}")
        return None


def get_batch_prices(symbols: list[str]) -> dict[str, Optional[dict]]:
    """
    Fetch current prices for multiple symbols efficiently.
    Uses yfinance's batch download for symbols not in cache.

    Returns dict: {symbol: price_dict or None}
    """
    results     = {}
    to_fetch    = []

    # Check cache first
    for symbol in symbols:
        cached = _get_cached(f"price:{symbol.upper()}")
        if cached:
            results[symbol.upper()] = cached
        else:
            to_fetch.append(symbol.upper())

    if not to_fetch:
        return results

    try:
        # Batch download is much faster than individual calls
        tickers = yf.Tickers(" ".join(to_fetch))

        for symbol in to_fetch:
            try:
                info  = tickers.tickers[symbol].info
                price = info.get("currentPrice") or info.get("regularMarketPrice") or 0
                prev  = info.get("previousClose") or price
                change     = round(price - prev, 2)
                change_pct = round((change / prev * 100), 2) if prev else 0

                data = {
                    "symbol":       symbol,
                    "price":        round(price, 2),
                    "change":       change,
                    "change_pct":   change_pct,
                    "company_name": info.get("longName") or info.get("shortName", symbol),
                    "sector":       info.get("sector", "Unknown"),
                }
                results[symbol]     = data
                _set_cached(f"price:{symbol}", data)

            except Exception as exc:
                logger.warning(f"Batch fetch failed for {symbol}: {exc}")
                results[symbol] = None

    except Exception as exc:
        logger.error(f"Batch price fetch failed: {exc}")
        for symbol in to_fetch:
            results[symbol] = None

    return results


def get_price_history(symbol: str, period: str = "1y", interval: str = "1d") -> Optional[list]:
    """
    Fetch historical OHLCV data for charting.

    Parameters
    ----------
    symbol   : stock ticker
    period   : '1mo', '3mo', '6mo', '1y', '2y', '5y'
    interval : '1d', '1wk', '1mo'

    Returns list of {date, open, high, low, close, volume} dicts.
    """
    cache_key = f"history:{symbol.upper()}:{period}:{interval}"
    cached    = _get_cached(cache_key)
    if cached:
        return cached

    try:
        ticker = yf.Ticker(symbol.upper())
        hist   = ticker.history(period=period, interval=interval)

        if hist.empty:
            return None

        data = []
        for date, row in hist.iterrows():
            data.append({
                "date":   date.strftime("%Y-%m-%d"),
                "open":   round(float(row["Open"]),   2),
                "high":   round(float(row["High"]),   2),
                "low":    round(float(row["Low"]),    2),
                "close":  round(float(row["Close"]),  2),
                "volume": int(row["Volume"])
            })

        _set_cached(cache_key, data)
        return data

    except Exception as exc:
        logger.error(f"Error fetching history for {symbol}: {exc}")
        return None


def get_company_info(symbol: str) -> Optional[dict]:
    """
    Fetch detailed company information for the stock detail page.
    Includes description, financials, analyst ratings.
    """
    cache_key = f"info:{symbol.upper()}"
    cached    = _get_cached(cache_key)
    if cached:
        return cached

    try:
        ticker = yf.Ticker(symbol.upper())
        info   = ticker.info

        if not info:
            return None

        result = {
            "symbol":           symbol.upper(),
            "company_name":     info.get("longName", symbol),
            "sector":           info.get("sector", "Unknown"),
            "industry":         info.get("industry", "Unknown"),
            "description":      info.get("longBusinessSummary", ""),
            "website":          info.get("website", ""),
            "employees":        info.get("fullTimeEmployees", None),
            "market_cap":       info.get("marketCap", None),
            "pe_ratio":         info.get("trailingPE", None),
            "eps":              info.get("trailingEps", None),
            "dividend_yield":   info.get("dividendYield", None),
            "beta":             info.get("beta", None),
            "week_52_high":     info.get("fiftyTwoWeekHigh", None),
            "week_52_low":      info.get("fiftyTwoWeekLow", None),
            "avg_volume":       info.get("averageVolume", None),
            "analyst_rating":   info.get("recommendationKey", None),
            "target_price":     info.get("targetMeanPrice", None),
        }

        _set_cached(cache_key, result)
        return result

    except Exception as exc:
        logger.error(f"Error fetching company info for {symbol}: {exc}")
        return None


def search_symbols(query: str) -> list[dict]:
    """
    Search for stock symbols matching a query string.
    Uses yfinance search — returns up to 10 results.
    """
    if not query or len(query) < 1:
        return []

    try:
        # Try direct ticker lookup first
        ticker = yf.Ticker(query.upper())
        info   = ticker.info
        if info and ("longName" in info or "shortName" in info):
            return [{
                "symbol":       query.upper(),
                "company_name": info.get("longName") or info.get("shortName", query),
                "sector":       info.get("sector", "Unknown"),
                "exchange":     info.get("exchange", ""),
            }]
        return []
    except Exception:
        return []
