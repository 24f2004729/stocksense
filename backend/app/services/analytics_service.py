# =============================================================================
#  stocksense / backend / app / services / analytics_service.py
#  ---------------------------------------------------------------------------
#  Portfolio Analytics Service
# =============================================================================

import logging
from app.models.models import Holding
from app.services.stock_service import get_batch_prices, get_price_history

logger = logging.getLogger(__name__)


def get_portfolio_summary(user_id: int) -> dict:
    """Calculate the complete portfolio summary for a user."""
    holdings = Holding.query.filter_by(user_id=user_id).all()

    if not holdings:
        return {
            "total_invested": 0,
            "current_value": 0,
            "total_pnl": 0,
            "total_pnl_pct": 0,
            "day_change": 0,
            "day_change_pct": 0,
            "holdings_count": 0,
            "price_source": "live",
            "holdings_detail": []
        }

    symbols = [h.symbol for h in holdings]
    price_data = get_batch_prices(symbols)

    total_invested = 0.0
    current_value = 0.0
    day_change_total = 0.0
    used_reference = False
    holdings_detail = []

    for holding in holdings:
        invested = holding.quantity * holding.avg_buy_price
        total_invested += invested

        price_info = price_data.get(holding.symbol)
        if price_info and price_info.get("is_reference"):
            used_reference = True

        current_price = price_info["price"] if price_info else holding.avg_buy_price
        market_value = holding.quantity * current_price
        current_value += market_value

        pnl = market_value - invested
        pnl_pct = round((pnl / invested * 100), 2) if invested else 0

        if price_info:
            day_change_total += holding.quantity * price_info.get("change", 0)

        holdings_detail.append({
            **holding.to_dict(),
            "current_price": current_price,
            "market_value": round(market_value, 2),
            "pnl": round(pnl, 2),
            "pnl_pct": pnl_pct,
            "day_change": round(holding.quantity * (price_info.get("change", 0) if price_info else 0), 2),
            "company_name": holding.company_name or (price_info.get("company_name", holding.symbol) if price_info else holding.symbol),
            "sector": holding.sector or (price_info.get("sector", "Unknown") if price_info else "Unknown"),
            "change_pct": price_info.get("change_pct", 0) if price_info else 0,
            "is_reference": bool(price_info.get("is_reference")) if price_info else False,
        })

    total_pnl = current_value - total_invested
    total_pnl_pct = round((total_pnl / total_invested * 100), 2) if total_invested else 0
    day_change_pct = round((day_change_total / (current_value - day_change_total) * 100), 2)         if (current_value - day_change_total) else 0

    return {
        "total_invested": round(total_invested, 2),
        "current_value": round(current_value, 2),
        "total_pnl": round(total_pnl, 2),
        "total_pnl_pct": total_pnl_pct,
        "day_change": round(day_change_total, 2),
        "day_change_pct": day_change_pct,
        "holdings_count": len(holdings),
        "price_source": "reference" if used_reference else "live",
        "holdings_detail": sorted(holdings_detail, key=lambda h: h["market_value"], reverse=True)
    }


def get_sector_allocation(user_id: int) -> list[dict]:
    """Calculate portfolio allocation by sector as percentages."""
    holdings = Holding.query.filter_by(user_id=user_id).all()
    if not holdings:
        return []

    symbols = [h.symbol for h in holdings]
    price_data = get_batch_prices(symbols)

    sector_totals: dict[str, float] = {}
    sector_counts: dict[str, int] = {}

    for holding in holdings:
        price_info = price_data.get(holding.symbol)
        current_price = price_info["price"] if price_info else holding.avg_buy_price
        market_value = holding.quantity * current_price
        sector = holding.sector or (price_info.get("sector") if price_info else None) or "Unknown"

        sector_totals[sector] = sector_totals.get(sector, 0) + market_value
        sector_counts[sector] = sector_counts.get(sector, 0) + 1

    total_value = sum(sector_totals.values())

    result = []
    for sector, value in sector_totals.items():
        result.append({
            "sector": sector,
            "value": round(value, 2),
            "percentage": round((value / total_value * 100), 2) if total_value else 0,
            "symbol_count": sector_counts[sector]
        })

    return sorted(result, key=lambda x: x["value"], reverse=True)


def get_portfolio_history(user_id: int, period: str = "1y") -> list[dict]:
    """Reconstruct historical portfolio value over time."""
    holdings = Holding.query.filter_by(user_id=user_id).all()
    if not holdings:
        return []

    date_value_map: dict[str, float] = {}

    for holding in holdings:
        history = get_price_history(holding.symbol, period=period, interval="1d")
        if not history:
            continue

        for day in history:
            date = day["date"]
            value = holding.quantity * day["close"]
            date_value_map[date] = date_value_map.get(date, 0) + value

    if not date_value_map:
        return []

    return [
        {"date": date, "value": round(value, 2)}
        for date, value in sorted(date_value_map.items())
    ]


def get_top_performers(user_id: int) -> dict:
    """Return the top 3 best and worst performing holdings by % P&L."""
    summary = get_portfolio_summary(user_id)
    details = summary.get("holdings_detail", [])

    if not details:
        return {"best": [], "worst": []}

    sorted_by_pnl = sorted(details, key=lambda h: h["pnl_pct"], reverse=True)

    return {
        "best": sorted_by_pnl[:3],
        "worst": sorted_by_pnl[-3:][::-1]
    }


def get_diversification_score(user_id: int) -> dict:
    """Calculate a diversification score (0-100) and letter grade (A-D)."""
    allocation = get_sector_allocation(user_id)
    holdings = Holding.query.filter_by(user_id=user_id).all()

    if not holdings:
        return {"score": 0, "grade": "N/A", "breakdown": {}}

    num_holdings = len(holdings)
    num_sectors = len(allocation)
    max_concentration = max((a["percentage"] for a in allocation), default=100)

    holdings_score = min(num_holdings / 20 * 33, 33)
    sectors_score = min(num_sectors / 10 * 33, 33)
    concentration_score = max(0, 33 - (max_concentration - 10) * 0.5)

    total_score = round(holdings_score + sectors_score + concentration_score)

    if total_score >= 80:
        grade = "A"
    elif total_score >= 60:
        grade = "B"
    elif total_score >= 40:
        grade = "C"
    else:
        grade = "D"

    return {
        "score": total_score,
        "grade": grade,
        "breakdown": {
            "num_holdings": num_holdings,
            "num_sectors": num_sectors,
            "max_concentration": round(max_concentration, 1),
            "largest_sector": allocation[0]["sector"] if allocation else "N/A"
        }
    }
