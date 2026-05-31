# =============================================================================
#  stocksense / backend / app / routes / auth.py
#  ---------------------------------------------------------------------------
#  Authentication Routes
#  ---------------------------------------------------------------------------
#  POST /api/auth/register  — create account
#  POST /api/auth/login     — get access + refresh tokens
#  POST /api/auth/refresh   — get new access token using refresh token
#  GET  /api/auth/me        — get current user profile
#  POST /api/auth/logout    — invalidate refresh token
# =============================================================================

from flask              import Blueprint, request, jsonify
from flask_jwt_extended import (
    create_access_token, create_refresh_token,
    jwt_required, get_jwt_identity
)
from app         import db, bcrypt
from app.models.models import User

auth_bp = Blueprint("auth", __name__)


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

    # Check for duplicate username or email
    if User.query.filter_by(username=data["username"]).first():
        return jsonify({"error": "Username already taken"}), 409
    if User.query.filter_by(email=data["email"]).first():
        return jsonify({"error": "Email already registered"}), 409

    # Hash password — never store plaintext
    password_hash = bcrypt.generate_password_hash(data["password"]).decode("utf-8")

    user = User(
        username=data["username"],
        email=data["email"],
        password_hash=password_hash
    )
    db.session.add(user)
    db.session.commit()

    access_token  = create_access_token(identity=str(user.id))
    refresh_token = create_refresh_token(identity=str(user.id))

    return jsonify({
        "message":       "Account created successfully",
        "user":          user.to_dict(),
        "access_token":  access_token,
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
    password   = data.get("password", "")

    if not identifier or not password:
        return jsonify({"error": "Username/email and password required"}), 400

    # Find by username or email
    user = (User.query.filter_by(username=identifier).first() or
            User.query.filter_by(email=identifier).first())

    if not user or not bcrypt.check_password_hash(user.password_hash, password):
        return jsonify({"error": "Invalid credentials"}), 401

    access_token  = create_access_token(identity=str(user.id))
    refresh_token = create_refresh_token(identity=str(user.id))

    return jsonify({
        "message":       "Login successful",
        "user":          user.to_dict(),
        "access_token":  access_token,
        "refresh_token": refresh_token
    }), 200


# ---------------------------------------------------------------------------
# POST /api/auth/refresh
# ---------------------------------------------------------------------------
@auth_bp.route("/refresh", methods=["POST"])
@jwt_required(refresh=True)
def refresh():
    """
    Issue a new access token using a valid refresh token.
    Called automatically by the frontend when access token expires.
    """
    user_id      = get_jwt_identity()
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
    user    = User.query.get_or_404(user_id)
    return jsonify({"user": user.to_dict()}), 200
