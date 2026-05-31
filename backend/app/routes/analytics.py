# =============================================================================
#  stocksense / backend / app / routes / analytics.py
#  ---------------------------------------------------------------------------
#  Analytics Routes — imported by app factory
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
    user_id = int(get_jwt_identity())
    return jsonify(get_portfolio_summary(user_id)), 200


@analytics_bp.route("/sector-allocation", methods=["GET"])
@jwt_required()
def sector_allocation():
    user_id = int(get_jwt_identity())
    return jsonify({"allocation": get_sector_allocation(user_id)}), 200


@analytics_bp.route("/portfolio-history", methods=["GET"])
@jwt_required()
def portfolio_history():
    user_id = int(get_jwt_identity())
    period  = request.args.get("period", "1y")
    return jsonify({"history": get_portfolio_history(user_id, period=period)}), 200


@analytics_bp.route("/top-performers", methods=["GET"])
@jwt_required()
def top_performers():
    user_id = int(get_jwt_identity())
    return jsonify(get_top_performers(user_id)), 200


@analytics_bp.route("/diversification", methods=["GET"])
@jwt_required()
def diversification():
    user_id = int(get_jwt_identity())
    return jsonify(get_diversification_score(user_id)), 200
