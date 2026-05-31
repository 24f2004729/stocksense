# =============================================================================
#  stocksense / backend / app / routes / watchlist.py
# =============================================================================

from flask              import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from app               import db
from app.models.models import Watchlist
from app.services.stock_service import get_batch_prices, get_current_price

watchlist_bp = Blueprint("watchlist", __name__)


@watchlist_bp.route("/", methods=["GET"])
@jwt_required()
def get_watchlist():
    """GET /api/watchlist/ — all watchlist items with live prices."""
    user_id = int(get_jwt_identity())
    items   = Watchlist.query.filter_by(user_id=user_id).all()

    if not items:
        return jsonify({"watchlist": []}), 200

    symbols    = [item.symbol for item in items]
    price_data = get_batch_prices(symbols)

    result = []
    for item in items:
        price_info    = price_data.get(item.symbol)
        current_price = price_info["price"] if price_info else None
        item_dict     = item.to_dict()
        item_dict["current_price"]  = current_price
        item_dict["change"]         = price_info.get("change")     if price_info else None
        item_dict["change_pct"]     = price_info.get("change_pct") if price_info else None

        # Check if price is at or below target
        if item.target_price and current_price:
            item_dict["target_reached"] = current_price <= item.target_price
        else:
            item_dict["target_reached"] = False

        result.append(item_dict)

    return jsonify({"watchlist": result}), 200


@watchlist_bp.route("/", methods=["POST"])
@jwt_required()
def add_to_watchlist():
    """POST /api/watchlist/ — add a symbol to the watchlist."""
    user_id = int(get_jwt_identity())
    data    = request.get_json()
    symbol  = data.get("symbol", "").upper().strip()

    if not symbol:
        return jsonify({"error": "Symbol required"}), 400

    if Watchlist.query.filter_by(user_id=user_id, symbol=symbol).first():
        return jsonify({"error": f"{symbol} already in watchlist"}), 409

    # Validate symbol exists
    stock_info = get_current_price(symbol)
    if not stock_info:
        return jsonify({"error": f"Symbol '{symbol}' not found"}), 404

    item = Watchlist(
        user_id      = user_id,
        symbol       = symbol,
        company_name = stock_info.get("company_name", symbol),
        target_price  = data.get("target_price"),
        alert_threshold = data.get("alert_threshold"),
        notes        = data.get("notes", "")
    )
    db.session.add(item)
    db.session.commit()

    return jsonify({"message": f"{symbol} added to watchlist", "item": item.to_dict()}), 201


@watchlist_bp.route("/<int:item_id>", methods=["DELETE"])
@jwt_required()
def remove_from_watchlist(item_id: int):
    """DELETE /api/watchlist/<item_id> — remove from watchlist."""
    user_id = int(get_jwt_identity())
    item    = Watchlist.query.filter_by(id=item_id, user_id=user_id).first_or_404()
    db.session.delete(item)
    db.session.commit()
    return jsonify({"message": f"{item.symbol} removed from watchlist"}), 200


# =============================================================================
#  stocksense / backend / app / routes / analytics.py
# =============================================================================

from flask              import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from app.services.analytics_service import (
    get_portfolio_summary, get_sector_allocation,
    get_portfolio_history, get_top_performers,
    get_diversification_score
)

analytics_bp = Blueprint("analytics", __name__)


@analytics_bp.route("/summary", methods=["GET"])
@jwt_required()
def summary():
    """GET /api/analytics/summary — portfolio summary for dashboard cards."""
    user_id = int(get_jwt_identity())
    return jsonify(get_portfolio_summary(user_id)), 200


@analytics_bp.route("/sector-allocation", methods=["GET"])
@jwt_required()
def sector_allocation():
    """GET /api/analytics/sector-allocation — data for pie chart."""
    user_id = int(get_jwt_identity())
    return jsonify({"allocation": get_sector_allocation(user_id)}), 200


@analytics_bp.route("/portfolio-history", methods=["GET"])
@jwt_required()
def portfolio_history():
    """GET /api/analytics/portfolio-history?period=1y — data for line chart."""
    user_id = int(get_jwt_identity())
    period  = request.args.get("period", "1y")
    return jsonify({"history": get_portfolio_history(user_id, period=period)}), 200


@analytics_bp.route("/top-performers", methods=["GET"])
@jwt_required()
def top_performers():
    """GET /api/analytics/top-performers — best and worst holdings."""
    user_id = int(get_jwt_identity())
    return jsonify(get_top_performers(user_id)), 200


@analytics_bp.route("/diversification", methods=["GET"])
@jwt_required()
def diversification():
    """GET /api/analytics/diversification — diversification score."""
    user_id = int(get_jwt_identity())
    return jsonify(get_diversification_score(user_id)), 200
