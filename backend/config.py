# =============================================================================
#  stocksense / backend / config.py
#  ---------------------------------------------------------------------------
#  Central configuration for the StockSense Flask backend.
#  Reads from environment variables with sensible defaults for development.
#  In production, set all variables via .env or your hosting platform's
#  environment variable panel.
# =============================================================================

import os
from datetime import timedelta


class Config:
    """Base configuration — shared across all environments."""

    # -----------------------------------------------------------------------
    # Flask core
    # -----------------------------------------------------------------------
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")
    DEBUG      = False
    TESTING    = False

    # -----------------------------------------------------------------------
    # PostgreSQL database
    # -----------------------------------------------------------------------
    # Format: postgresql://user:password@host:port/dbname
    _raw_db_url = os.environ.get(
        "DATABASE_URL",
        "postgresql://postgres:password@localhost:5432/stocksense"
    )
    SQLALCHEMY_DATABASE_URI = _raw_db_url.replace("postgres://", "postgresql://", 1) if _raw_db_url.startswith("postgres://") else _raw_db_url
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,      # reconnect if connection dropped
        "pool_recycle":  300,       # recycle connections every 5 min
    }

    # -----------------------------------------------------------------------
    # JWT Authentication
    # -----------------------------------------------------------------------
    JWT_SECRET_KEY             = os.environ.get("JWT_SECRET_KEY", "jwt-secret-change-in-production")
    JWT_ACCESS_TOKEN_EXPIRES   = timedelta(hours=1)
    JWT_REFRESH_TOKEN_EXPIRES  = timedelta(days=30)

    # -----------------------------------------------------------------------
    # CORS
    # -----------------------------------------------------------------------
    CORS_ORIGINS = os.environ.get("CORS_ORIGINS", "http://localhost:3000").split(",")

    # -----------------------------------------------------------------------
    # Stock data cache (seconds)
    # -----------------------------------------------------------------------
    # yfinance API calls are rate-limited — cache responses to avoid hitting limits
    STOCK_CACHE_TTL = int(os.environ.get("STOCK_CACHE_TTL", "300"))   # 5 minutes default


class DevelopmentConfig(Config):
    """Development-specific config — verbose logging, debug mode."""
    DEBUG = True
    SQLALCHEMY_ECHO = True   # log all SQL queries to console


class ProductionConfig(Config):
    """Production config — strict security settings."""
    DEBUG                 = False
    SQLALCHEMY_ECHO       = False
    JWT_COOKIE_SECURE     = True
    SESSION_COOKIE_SECURE = True


class TestingConfig(Config):
    """Testing config — uses SQLite in-memory for speed."""
    TESTING                 = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=5)


# Map string names to config classes — used by create_app()
config_map = {
    "development": DevelopmentConfig,
    "production":  ProductionConfig,
    "testing":     TestingConfig,
    "default":     DevelopmentConfig,
}
