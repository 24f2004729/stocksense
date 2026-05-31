# =============================================================================
#  stocksense / backend / app / routes / stocks.py
# =============================================================================

from flask              import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required

from app.services.stock_service import (
    get_current_price, get_price_history,
    get_company_info, search_symbols
)

stocks_bp = Blueprint("stocks", __name__)


@stocks_bp.route("/quote/<symbol>", methods=["GET"])
@jwt_required()
def get_quote(symbol: str):
    """GET /api/stocks/quote/<symbol> — live price + basic info."""
    data = get_current_price(symbol.upper())
    if not data:
        return jsonify({"error": f"Symbol '{symbol}' not found"}), 404
    return jsonify(data), 200


@stocks_bp.route("/history/<symbol>", methods=["GET"])
@jwt_required()
def get_history(symbol: str):
    """
    GET /api/stocks/history/<symbol>?period=1y&interval=1d
    Historical OHLCV data for price charts.
    period  : 1mo | 3mo | 6mo | 1y | 2y | 5y
    interval: 1d  | 1wk | 1mo
    """
    period   = request.args.get("period",   "1y")
    interval = request.args.get("interval", "1d")
    data     = get_price_history(symbol.upper(), period=period, interval=interval)
    if not data:
        return jsonify({"error": f"No history for '{symbol}'"}), 404
    return jsonify({"symbol": symbol.upper(), "period": period, "data": data}), 200


@stocks_bp.route("/info/<symbol>", methods=["GET"])
@jwt_required()
def get_info(symbol: str):
    """GET /api/stocks/info/<symbol> — full company info."""
    data = get_company_info(symbol.upper())
    if not data:
        return jsonify({"error": f"Symbol '{symbol}' not found"}), 404
    return jsonify(data), 200


@stocks_bp.route("/search", methods=["GET"])
@jwt_required()
def search():
    """GET /api/stocks/search?q=apple — symbol search."""
    query = request.args.get("q", "").strip()
    if not query:
        return jsonify({"error": "Query parameter 'q' required"}), 400
    results = search_symbols(query)
    return jsonify({"results": results}), 200
