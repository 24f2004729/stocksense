# =============================================================================
#  stocksense / backend / app / routes / auth.py
#  ---------------------------------------------------------------------------
#  Authentication & Sandboxed Demo Routes
#  ---------------------------------------------------------------------------
#  POST /api/auth/register    - create account
#  POST /api/auth/login       - get access + refresh tokens
#  POST /api/auth/demo        - sign into pre-seeded sandbox demo portfolio
#  POST /api/auth/demo/reset  - reset demo portfolio back to default snapshot
#  POST /api/auth/refresh     - get new access token using refresh token
#  GET  /api/auth/me          - get current user profile
# =============================================================================

from datetime import datetime, timezone
import secrets

from flask import Blueprint, request, jsonify
from flask_jwt_extended import (
    create_access_token, create_refresh_token,
    jwt_required, get_jwt_identity
)
from sqlalchemy.exc import IntegrityError

from app import db, bcrypt
from app.models.models import User, Holding, Transaction, Watchlist

auth_bp = Blueprint("auth", __name__)

DEMO_USERNAME = "demo_investor"
DEMO_EMAIL = "demo@stocksense.example"

# 8 diversified USD holdings across 5 sectors with exact weighted-average cost basis
DEMO_HOLDINGS = [
    {
        "symbol": "AAPL",
        "company_name": "Apple Inc.",
        "quantity": 24.0,
        "avg_buy_price": 188.50,
        "sector": "Technology",
        "transactions": [
            ("BUY", 14.0, 181.00, "2025-10-14T14:30:00+00:00", "Core position entry"),
            ("BUY", 10.0, 199.00, "2026-02-19T15:10:00+00:00", "Added on services revenue growth"),
        ],
    },
    {
        "symbol": "MSFT",
        "company_name": "Microsoft Corporation",
        "quantity": 12.0,
        "avg_buy_price": 392.00,
        "sector": "Technology",
        "transactions": [
            ("BUY", 7.0, 378.00, "2025-11-03T14:45:00+00:00", "Cloud & enterprise software allocation"),
            ("BUY", 5.0, 411.60, "2026-04-08T16:00:00+00:00", "Dollar-cost averaging tranche"),
        ],
    },
    {
        "symbol": "NVDA",
        "company_name": "NVIDIA Corporation",
        "quantity": 30.0,
        "avg_buy_price": 96.40,
        "sector": "Technology",
        "transactions": [
            ("BUY", 22.0, 82.50, "2025-11-10T15:00:00+00:00", "AI infrastructure thesis"),
            ("BUY", 10.0, 126.98, "2026-03-17T14:20:00+00:00", "Added after datacenter guidance"),
            ("SELL", 2.0, 131.50, "2026-08-18T18:30:00+00:00", "Partial profit booking after rally"),
        ],
    },
    {
        "symbol": "JPM",
        "company_name": "JPMorgan Chase & Co.",
        "quantity": 18.0,
        "avg_buy_price": 194.20,
        "sector": "Financial Services",
        "transactions": [
            ("BUY", 18.0, 194.20, "2025-12-05T15:15:00+00:00", "Banking core dividend holding"),
        ],
    },
    {
        "symbol": "V",
        "company_name": "Visa Inc.",
        "quantity": 10.0,
        "avg_buy_price": 272.80,
        "sector": "Financial Services",
        "transactions": [
            ("BUY", 10.0, 272.80, "2026-01-22T15:40:00+00:00", "Payments network moat"),
        ],
    },
    {
        "symbol": "JNJ",
        "company_name": "Johnson & Johnson",
        "quantity": 16.0,
        "avg_buy_price": 158.10,
        "sector": "Healthcare",
        "transactions": [
            ("BUY", 16.0, 158.10, "2026-01-09T16:10:00+00:00", "Defensive healthcare weight"),
        ],
    },
    {
        "symbol": "AMZN",
        "company_name": "Amazon.com Inc.",
        "quantity": 18.0,
        "avg_buy_price": 176.50,
        "sector": "Consumer Cyclical",
        "transactions": [
            ("BUY", 10.0, 168.50, "2025-10-28T14:50:00+00:00", "AWS + retail margin recovery"),
            ("BUY", 8.0, 186.50, "2026-05-14T15:25:00+00:00", "Added post Q1 operating leverage"),
        ],
    },
    {
        "symbol": "XOM",
        "company_name": "Exxon Mobil Corporation",
        "quantity": 22.0,
        "avg_buy_price": 108.40,
        "sector": "Energy",
        "transactions": [
            ("BUY", 22.0, 108.40, "2026-02-04T16:30:00+00:00", "Inflation hedge & energy yield"),
        ],
    },
]

DEMO_WATCHLIST = [
    ("GOOGL", "Alphabet Inc.", 165.00, 158.00, "Watching cloud growth vs capex"),
    ("META", "Meta Platforms Inc.", 510.00, 490.00, "Entry target on pullback"),
    ("COST", "Costco Wholesale Corp.", 820.00, 795.00, "High quality; waiting on valuation"),
    ("TSLA", "Tesla Inc.", 235.00, 220.00, "Tracking gross margin inflection"),
]


def _serialize_user(user: User) -> dict:
    data = user.to_dict()
    data["is_demo"] = user.username == DEMO_USERNAME
    return data


def _seed_demo_portfolio(user_id: int, reset: bool = False) -> None:
    """Idempotently populate (or reset) the sandbox demo investor account."""
    if reset:
        # Delete holdings first (cascades transactions) then watchlist
        for h in Holding.query.filter_by(user_id=user_id).all():
            db.session.delete(h)
        Watchlist.query.filter_by(user_id=user_id).delete()
        db.session.commit()

    if Holding.query.filter_by(user_id=user_id).count() == 0:
        for item in DEMO_HOLDINGS:
            holding = Holding(
                user_id=user_id,
                symbol=item["symbol"],
                company_name=item["company_name"],
                quantity=item["quantity"],
                avg_buy_price=item["avg_buy_price"],
                sector=item["sector"],
            )
            db.session.add(holding)
            db.session.flush()
            for tx_type, qty, price, iso_ts, note in item["transactions"]:
                db.session.add(
                    Transaction(
                        holding_id=holding.id,
                        transaction_type=tx_type,
                        quantity=qty,
                        price_per_share=price,
                        transaction_date=datetime.fromisoformat(iso_ts).replace(tzinfo=timezone.utc),
                        notes=note,
                    )
                )
        db.session.commit()

    if Watchlist.query.filter_by(user_id=user_id).count() == 0:
        for symbol, company_name, target, alert, note in DEMO_WATCHLIST:
            db.session.add(
                Watchlist(
                    user_id=user_id,
                    symbol=symbol,
                    company_name=company_name,
                    target_price=target,
                    alert_threshold=alert,
                    notes=note,
                )
            )
        db.session.commit()


def _validate_register_input(data: dict) -> tuple[bool, str]:
    """Validate registration input fields."""
    if not data.get("username") or len(data["username"]) < 3:
        return False, "Username must be at least 3 characters"
    if not data.get("email") or "@" not in data["email"]:
        return False, "Valid email required"
    if not data.get("password") or len(data["password"]) < 6:
        return False, "Password must be at least 6 characters"
    return True, ""


# ---------------------------------------------------------------------------
# POST /api/auth/register
# ---------------------------------------------------------------------------
@auth_bp.route("/register", methods=["POST"])
def register():
    """
    Create a new user account.
    Hashes password with bcrypt before storing.
    Returns access + refresh tokens on success.
    """
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided"}), 400

    valid, msg = _validate_register_input(data)
    if not valid:
        return jsonify({"error": msg}), 400

    if User.query.filter_by(username=data["username"]).first():
        return jsonify({"error": "Username already taken"}), 409
    if User.query.filter_by(email=data["email"]).first():
        return jsonify({"error": "Email already registered"}), 409

    password_hash = bcrypt.generate_password_hash(data["password"]).decode("utf-8")

    user = User(
        username=data["username"],
        email=data["email"],
        password_hash=password_hash
    )
    db.session.add(user)
    db.session.commit()

    access_token = create_access_token(identity=str(user.id))
    refresh_token = create_refresh_token(identity=str(user.id))

    return jsonify({
        "message": "Account created successfully",
        "user": _serialize_user(user),
        "access_token": access_token,
        "refresh_token": refresh_token
    }), 201


# ---------------------------------------------------------------------------
# POST /api/auth/login
# ---------------------------------------------------------------------------
@auth_bp.route("/login", methods=["POST"])
def login():
    """
    Authenticate with username/email + password.
    Returns access token (short-lived) and refresh token (long-lived).
    """
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided"}), 400

    identifier = data.get("username") or data.get("email", "")
    password = data.get("password", "")

    if not identifier or not password:
        return jsonify({"error": "Username/email and password required"}), 400

    user = (User.query.filter_by(username=identifier).first() or
            User.query.filter_by(email=identifier).first())

    if not user or not bcrypt.check_password_hash(user.password_hash, password):
        return jsonify({"error": "Invalid credentials"}), 401

    access_token = create_access_token(identity=str(user.id))
    refresh_token = create_refresh_token(identity=str(user.id))

    return jsonify({
        "message": "Login successful",
        "user": _serialize_user(user),
        "access_token": access_token,
        "refresh_token": refresh_token
    }), 200


# ---------------------------------------------------------------------------
# POST /api/auth/demo
# ---------------------------------------------------------------------------
@auth_bp.route("/demo", methods=["POST"])
def demo_login():
    """
    Sign into the dedicated sandbox demo account with zero signup.
    Seeds 8 USD holdings across 5 sectors, 13 trade logs, and 4 watchlist items.
    Uses an unguessable random password hash so direct password login is blocked.
    """
    payload = request.get_json(silent=True) or {}
    should_reset = bool(payload.get("reset", False))

    user = User.query.filter_by(username=DEMO_USERNAME).first()
    if not user:
        try:
            random_pw = secrets.token_urlsafe(32)
            user = User(
                username=DEMO_USERNAME,
                email=DEMO_EMAIL,
                password_hash=bcrypt.generate_password_hash(random_pw).decode("utf-8"),
            )
            db.session.add(user)
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            user = User.query.filter_by(username=DEMO_USERNAME).first()

    try:
        _seed_demo_portfolio(user.id, reset=should_reset)
    except IntegrityError:
        # Handle simultaneous first-click demo seeding safely
        db.session.rollback()

    access_token = create_access_token(identity=str(user.id))
    refresh_token = create_refresh_token(identity=str(user.id))

    return jsonify({
        "message": "Demo workspace ready",
        "user": _serialize_user(user),
        "access_token": access_token,
        "refresh_token": refresh_token,
        "holdings_count": Holding.query.filter_by(user_id=user.id).count(),
        "watchlist_count": Watchlist.query.filter_by(user_id=user.id).count(),
    }), 200


# ---------------------------------------------------------------------------
# POST /api/auth/demo/reset
# ---------------------------------------------------------------------------
@auth_bp.route("/demo/reset", methods=["POST"])
@jwt_required()
def reset_demo():
    """Reset the sandbox demo portfolio back to its default seeded snapshot."""
    user_id = int(get_jwt_identity())
    user = User.query.get_or_404(user_id)
    if user.username != DEMO_USERNAME:
        return jsonify({"error": "Reset is only available for the demo sandbox account"}), 403

    _seed_demo_portfolio(user.id, reset=True)
    return jsonify({
        "message": "Demo portfolio reset to default snapshot",
        "holdings_count": Holding.query.filter_by(user_id=user.id).count(),
        "watchlist_count": Watchlist.query.filter_by(user_id=user.id).count(),
    }), 200


# ---------------------------------------------------------------------------
# POST /api/auth/refresh
# ---------------------------------------------------------------------------
@auth_bp.route("/refresh", methods=["POST"])
@jwt_required(refresh=True)
def refresh():
    """Issue a new access token using a valid refresh token."""
    user_id = get_jwt_identity()
    access_token = create_access_token(identity=user_id)
    return jsonify({"access_token": access_token}), 200


# ---------------------------------------------------------------------------
# GET /api/auth/me
# ---------------------------------------------------------------------------
@auth_bp.route("/me", methods=["GET"])
@jwt_required()
def get_me():
    """Return the current authenticated user's profile."""
    user_id = int(get_jwt_identity())
    user = User.query.get_or_404(user_id)
    return jsonify({"user": _serialize_user(user)}), 200
