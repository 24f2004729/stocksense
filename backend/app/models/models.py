# =============================================================================
#  stocksense / backend / app / models / models.py
#  ---------------------------------------------------------------------------
#  SQLAlchemy ORM Models
#  ---------------------------------------------------------------------------
#  Four tables:
#    User      — registered accounts (hashed password, JWT auth)
#    Holding   — stocks the user owns (symbol, quantity, buy price, buy date)
#    Transaction — buy/sell history per holding
#    Watchlist — stocks the user is watching but doesn't own
#
#  Relationships:
#    User 1──* Holding
#    User 1──* Watchlist
#    Holding 1──* Transaction
# =============================================================================

from datetime import datetime, timezone
from app      import db


# =============================================================================
#  User
# =============================================================================

class User(db.Model):
    """
    Registered user account.
    Password is never stored in plaintext — bcrypt hash only.
    """
    __tablename__ = "users"

    id         = db.Column(db.Integer,     primary_key=True)
    username   = db.Column(db.String(80),  unique=True, nullable=False, index=True)
    email      = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime,    default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime,    default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    holdings  = db.relationship("Holding",   back_populates="user", cascade="all, delete-orphan", lazy="dynamic")
    watchlist = db.relationship("Watchlist", back_populates="user", cascade="all, delete-orphan", lazy="dynamic")

    def to_dict(self) -> dict:
        return {
            "id":         self.id,
            "username":   self.username,
            "email":      self.email,
            "created_at": self.created_at.isoformat()
        }

    def __repr__(self):
        return f"<User {self.username}>"


# =============================================================================
#  Holding
# =============================================================================

class Holding(db.Model):
    """
    A stock position currently held by the user.
    Represents the current state (not history — that's in Transaction).

    avg_buy_price is recalculated whenever a buy transaction is added.
    quantity is reduced (or holding deleted) when a sell transaction is added.
    """
    __tablename__ = "holdings"

    id            = db.Column(db.Integer,     primary_key=True)
    user_id       = db.Column(db.Integer,     db.ForeignKey("users.id"), nullable=False, index=True)
    symbol        = db.Column(db.String(20),  nullable=False)          # e.g. "AAPL", "TSLA"
    company_name  = db.Column(db.String(200), nullable=True)           # e.g. "Apple Inc."
    quantity      = db.Column(db.Float,       nullable=False)          # shares held
    avg_buy_price = db.Column(db.Float,       nullable=False)          # weighted average buy price
    sector        = db.Column(db.String(100), nullable=True)           # e.g. "Technology"
    created_at    = db.Column(db.DateTime,    default=lambda: datetime.now(timezone.utc))
    updated_at    = db.Column(db.DateTime,    default=lambda: datetime.now(timezone.utc),
                              onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    user         = db.relationship("User",        back_populates="holdings")
    transactions = db.relationship("Transaction", back_populates="holding",
                                   cascade="all, delete-orphan", lazy="dynamic",
                                   order_by="Transaction.transaction_date.desc()")

    # Composite unique constraint — one holding per symbol per user
    __table_args__ = (db.UniqueConstraint("user_id", "symbol", name="uq_user_symbol"),)

    @property
    def total_invested(self) -> float:
        """Total capital invested in this holding."""
        return round(self.quantity * self.avg_buy_price, 2)

    def to_dict(self) -> dict:
        return {
            "id":            self.id,
            "symbol":        self.symbol,
            "company_name":  self.company_name,
            "quantity":      self.quantity,
            "avg_buy_price": self.avg_buy_price,
            "total_invested": self.total_invested,
            "sector":        self.sector,
            "created_at":    self.created_at.isoformat()
        }

    def __repr__(self):
        return f"<Holding {self.symbol} × {self.quantity}>"


# =============================================================================
#  Transaction
# =============================================================================

class Transaction(db.Model):
    """
    Individual buy or sell event for a holding.
    Provides a complete audit trail of all trades.

    On BUY  → updates Holding.avg_buy_price (weighted average) and Holding.quantity
    On SELL → reduces Holding.quantity (holding deleted if quantity reaches 0)
    """
    __tablename__ = "transactions"

    id               = db.Column(db.Integer,    primary_key=True)
    holding_id       = db.Column(db.Integer,    db.ForeignKey("holdings.id"), nullable=False, index=True)
    transaction_type = db.Column(db.String(4),  nullable=False)    # "BUY" or "SELL"
    quantity         = db.Column(db.Float,      nullable=False)    # shares bought or sold
    price_per_share  = db.Column(db.Float,      nullable=False)    # price at time of transaction
    transaction_date = db.Column(db.DateTime,   nullable=False, default=lambda: datetime.now(timezone.utc))
    notes            = db.Column(db.String(500), nullable=True)

    # Relationship
    holding = db.relationship("Holding", back_populates="transactions")

    @property
    def total_value(self) -> float:
        """Total value of this transaction."""
        return round(self.quantity * self.price_per_share, 2)

    def to_dict(self) -> dict:
        return {
            "id":               self.id,
            "holding_id":       self.holding_id,
            "symbol":           self.holding.symbol if self.holding else None,
            "transaction_type": self.transaction_type,
            "quantity":         self.quantity,
            "price_per_share":  self.price_per_share,
            "total_value":      self.total_value,
            "transaction_date": self.transaction_date.isoformat(),
            "notes":            self.notes
        }

    def __repr__(self):
        return f"<Transaction {self.transaction_type} {self.quantity}>"


# =============================================================================
#  Watchlist
# =============================================================================

class Watchlist(db.Model):
    """
    Stocks the user is monitoring but hasn't bought yet.
    Stores a target buy price and alert threshold.
    """
    __tablename__ = "watchlist"

    id             = db.Column(db.Integer,     primary_key=True)
    user_id        = db.Column(db.Integer,     db.ForeignKey("users.id"), nullable=False, index=True)
    symbol         = db.Column(db.String(20),  nullable=False)
    company_name   = db.Column(db.String(200), nullable=True)
    target_price   = db.Column(db.Float,       nullable=True)    # price user wants to buy at
    alert_threshold = db.Column(db.Float,      nullable=True)    # alert if price drops below this
    notes          = db.Column(db.String(500), nullable=True)
    added_at       = db.Column(db.DateTime,    default=lambda: datetime.now(timezone.utc))

    # Relationship
    user = db.relationship("User", back_populates="watchlist")

    # Composite unique — one watchlist entry per symbol per user
    __table_args__ = (db.UniqueConstraint("user_id", "symbol", name="uq_watchlist_user_symbol"),)

    def to_dict(self) -> dict:
        return {
            "id":              self.id,
            "symbol":          self.symbol,
            "company_name":    self.company_name,
            "target_price":    self.target_price,
            "alert_threshold": self.alert_threshold,
            "notes":           self.notes,
            "added_at":        self.added_at.isoformat()
        }

    def __repr__(self):
        return f"<Watchlist {self.symbol}>"
