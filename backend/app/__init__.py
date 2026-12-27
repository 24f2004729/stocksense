# =============================================================================
#  stocksense / backend / app / __init__.py
#  ---------------------------------------------------------------------------
#  Flask Application Factory
#  ---------------------------------------------------------------------------
#  Uses the factory pattern so the app can be created with different configs
#  (development, production, testing) without global state.
#
#  All extensions (SQLAlchemy, JWT, CORS) are initialised here and attached
#  to the app instance, not imported directly in route files.
# =============================================================================

from flask            import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from flask_cors       import CORS
from flask_bcrypt     import Bcrypt

# ---------------------------------------------------------------------------
# Extension instances — created without app binding (init_app pattern)
# ---------------------------------------------------------------------------
db     = SQLAlchemy()
jwt    = JWTManager()
bcrypt = Bcrypt()


def create_app(config_name: str = "default") -> Flask:
    """
    Application factory.

    Parameters
    ----------
    config_name : str
        One of: 'development', 'production', 'testing', 'default'

    Returns
    -------
    Flask app instance with all extensions and blueprints registered.
    """
    from config import config_map

    app = Flask(__name__)
    app.config.from_object(config_map[config_name])

    # -----------------------------------------------------------------------
    # Initialise extensions
    # -----------------------------------------------------------------------
    db.init_app(app)
    jwt.init_app(app)
    bcrypt.init_app(app)

    # CORS — allow requests from the React dev server and production frontend
    CORS(app, origins=app.config["CORS_ORIGINS"], supports_credentials=True)

    # -----------------------------------------------------------------------
    # Register blueprints
    # -----------------------------------------------------------------------
    from app.routes.auth      import auth_bp
    from app.routes.portfolio import portfolio_bp
    from app.routes.stocks    import stocks_bp
    from app.routes.watchlist import watchlist_bp
    from app.routes.analytics import analytics_bp

    app.register_blueprint(auth_bp,      url_prefix="/api/auth")
    app.register_blueprint(portfolio_bp, url_prefix="/api/portfolio")
    app.register_blueprint(stocks_bp,    url_prefix="/api/stocks")
    app.register_blueprint(watchlist_bp, url_prefix="/api/watchlist")
    app.register_blueprint(analytics_bp, url_prefix="/api/analytics")

    # -----------------------------------------------------------------------
    # Create database tables on first run
    # -----------------------------------------------------------------------
    @app.route("/api/health", methods=["GET"])
    def health():
        return {"status": "ok", "database_configured": "DATABASE_URL" in __import__("os").environ}, 200

    with app.app_context():
        try:
            db.create_all()
        except Exception as exc:
            import logging
            logging.getLogger(__name__).warning("Skipping db.create_all() on startup: %s", exc)

    return app
