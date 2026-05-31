# =============================================================================
#  stocksense / backend / app / routes / portfolio.py
#  ---------------------------------------------------------------------------
#  Portfolio Routes
#  ---------------------------------------------------------------------------
#  GET    /api/portfolio/               — list all holdings with live prices
#  POST   /api/portfolio/buy            — add a buy transaction
#  POST   /api/portfolio/sell           — add a sell transaction
#  DELETE /api/portfolio/<holding_id>   — remove a holding entirely
#  GET    /api/portfolio/transactions   — full transaction history
# =============================================================================

from flask              import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime           import datetime

from app               import db
from app.models.models import Holding, Transaction
from app.services.stock_service    import get_current_price
from app.services.analytics_service import get_portfolio_summary

portfolio_bp = Blueprint("portfolio", __name__)


# ---------------------------------------------------------------------------
# GET /api/portfolio/
# ---------------------------------------------------------------------------
@portfolio_bp.route("/", methods=["GET"])
@jwt_required()
def get_portfolio():
    """
    Return all holdings with live prices and P&L for the authenticated user.
    This is the main data source for the portfolio table and summary cards.
    """
    user_id = int(get_jwt_identity())
    summary = get_portfolio_summary(user_id)
    return jsonify(summary), 200


# ---------------------------------------------------------------------------
# POST /api/portfolio/buy
# ---------------------------------------------------------------------------
@portfolio_bp.route("/buy", methods=["POST"])
@jwt_required()
def buy_stock():
    """
    Record a buy transaction.

    Request body:
        symbol          : str   — stock ticker (e.g. "AAPL")
        quantity        : float — number of shares bought
        price_per_share : float — price at time of purchase
        date            : str   — ISO date string (optional, defaults to now)
        notes           : str   — optional notes

    Logic:
        - If holding exists → recalculate weighted average buy price and add quantity
        - If new holding → create Holding record
        - Always create a Transaction record for audit trail
    """
    user_id = int(get_jwt_identity())
    data    = request.get_json()

    if not data:
        return jsonify({"error": "No data provided"}), 400

    symbol          = data.get("symbol", "").upper().strip()
    quantity        = float(data.get("quantity", 0))
    price_per_share = float(data.get("price_per_share", 0))

    if not symbol:
        return jsonify({"error": "Symbol required"}), 400
    if quantity <= 0:
        return jsonify({"error": "Quantity must be positive"}), 400
    if price_per_share <= 0:
        return jsonify({"error": "Price must be positive"}), 400

    # Fetch company info to store alongside holding
    stock_info   = get_current_price(symbol)
    company_name = stock_info.get("company_name", symbol) if stock_info else symbol
    sector       = stock_info.get("sector", "Unknown") if stock_info else "Unknown"

    # Parse optional transaction date
    tx_date = datetime.utcnow()
    if data.get("date"):
        try:
            tx_date = datetime.fromisoformat(data["date"])
        except ValueError:
            pass

    # Find or create holding
    holding = Holding.query.filter_by(user_id=user_id, symbol=symbol).first()

    if holding:
        # Recalculate weighted average buy price
        # new_avg = (old_qty × old_avg + new_qty × new_price) / (old_qty + new_qty)
        total_qty    = holding.quantity + quantity
        holding.avg_buy_price = round(
            (holding.quantity * holding.avg_buy_price + quantity * price_per_share) / total_qty, 4
        )
        holding.quantity     = round(total_qty, 6)
        holding.company_name = company_name
        holding.sector       = sector
    else:
        holding = Holding(
            user_id       = user_id,
            symbol        = symbol,
            company_name  = company_name,
            quantity      = round(quantity, 6),
            avg_buy_price = round(price_per_share, 4),
            sector        = sector
        )
        db.session.add(holding)
        db.session.flush()   # get holding.id before creating transaction

    # Always record the transaction
    transaction = Transaction(
        holding_id       = holding.id,
        transaction_type = "BUY",
        quantity         = round(quantity, 6),
        price_per_share  = round(price_per_share, 4),
        transaction_date = tx_date,
        notes            = data.get("notes", "")
    )
    db.session.add(transaction)
    db.session.commit()

    return jsonify({
        "message":     f"Bought {quantity} shares of {symbol}",
        "holding":     holding.to_dict(),
        "transaction": transaction.to_dict()
    }), 201


# ---------------------------------------------------------------------------
# POST /api/portfolio/sell
# ---------------------------------------------------------------------------
@portfolio_bp.route("/sell", methods=["POST"])
@jwt_required()
def sell_stock():
    """
    Record a sell transaction.
    Reduces holding quantity — deletes holding if fully sold.

    Request body:
        symbol          : str
        quantity        : float
        price_per_share : float
        date            : str (optional)
        notes           : str (optional)
    """
    user_id = int(get_jwt_identity())
    data    = request.get_json()

    symbol          = data.get("symbol", "").upper().strip()
    quantity        = float(data.get("quantity", 0))
    price_per_share = float(data.get("price_per_share", 0))

    if not symbol or quantity <= 0 or price_per_share <= 0:
        return jsonify({"error": "symbol, quantity, and price required"}), 400

    holding = Holding.query.filter_by(user_id=user_id, symbol=symbol).first()
    if not holding:
        return jsonify({"error": f"No holding found for {symbol}"}), 404

    if quantity > holding.quantity:
        return jsonify({
            "error": f"Cannot sell {quantity} shares — only {holding.quantity} held"
        }), 400

    tx_date = datetime.utcnow()
    if data.get("date"):
        try:
            tx_date = datetime.fromisoformat(data["date"])
        except ValueError:
            pass

    # Record the sell transaction
    transaction = Transaction(
        holding_id       = holding.id,
        transaction_type = "SELL",
        quantity         = round(quantity, 6),
        price_per_share  = round(price_per_share, 4),
        transaction_date = tx_date,
        notes            = data.get("notes", "")
    )
    db.session.add(transaction)

    # Update or delete holding
    new_quantity = round(holding.quantity - quantity, 6)
    if new_quantity <= 0.0001:   # floating point tolerance
        db.session.delete(holding)
        holding_dict = holding.to_dict()
    else:
        holding.quantity = new_quantity
        holding_dict     = holding.to_dict()

    db.session.commit()

    realised_pnl = round((price_per_share - holding.avg_buy_price) * quantity, 2)

    return jsonify({
        "message":      f"Sold {quantity} shares of {symbol}",
        "realised_pnl": realised_pnl,
        "holding":      holding_dict,
        "transaction":  transaction.to_dict()
    }), 200


# ---------------------------------------------------------------------------
# DELETE /api/portfolio/<holding_id>
# ---------------------------------------------------------------------------
@portfolio_bp.route("/<int:holding_id>", methods=["DELETE"])
@jwt_required()
def delete_holding(holding_id: int):
    """Remove a holding and all its transactions."""
    user_id = int(get_jwt_identity())
    holding = Holding.query.filter_by(id=holding_id, user_id=user_id).first_or_404()
    db.session.delete(holding)
    db.session.commit()
    return jsonify({"message": f"Holding {holding.symbol} removed"}), 200


# ---------------------------------------------------------------------------
# GET /api/portfolio/transactions
# ---------------------------------------------------------------------------
@portfolio_bp.route("/transactions", methods=["GET"])
@jwt_required()
def get_transactions():
    """
    Return full transaction history for the user, most recent first.
    Supports optional ?symbol= filter.
    """
    user_id = int(get_jwt_identity())
    symbol  = request.args.get("symbol", "").upper()

    holdings = Holding.query.filter_by(user_id=user_id).all()
    holding_ids = [h.id for h in holdings]

    query = Transaction.query.filter(Transaction.holding_id.in_(holding_ids))
    if symbol:
        symbol_holding = Holding.query.filter_by(user_id=user_id, symbol=symbol).first()
        if symbol_holding:
            query = query.filter_by(holding_id=symbol_holding.id)

    transactions = query.order_by(Transaction.transaction_date.desc()).all()

    return jsonify({
        "transactions": [t.to_dict() for t in transactions],
        "count": len(transactions)
    }), 200
