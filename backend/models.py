from sqlalchemy import Column, Integer, String, Float, DateTime, Date, Boolean, ForeignKey, Text, Enum, Index
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from database import Base


class TransactionType(str, enum.Enum):
    PURCHASE = "purchase"
    SALE = "sale"
    EXCHANGE = "exchange"


class Chamber(str, enum.Enum):
    SENATE = "senate"
    HOUSE = "house"


class Politician(Base):
    __tablename__ = "politicians"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    normalized_name = Column(String(255), nullable=False, index=True)
    first_name = Column(String(100))
    last_name = Column(String(100))
    chamber = Column(Enum(Chamber), nullable=False, index=True)
    state = Column(String(2))
    party = Column(String(50))

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    trades = relationship("Trade", back_populates="politician")
    performance_metrics = relationship("PerformanceMetric", back_populates="politician")

    __table_args__ = (
        Index('idx_politician_chamber_name', 'chamber', 'normalized_name'),
    )


class Trade(Base):
    __tablename__ = "trades"

    id = Column(Integer, primary_key=True, index=True)
    politician_id = Column(Integer, ForeignKey("politicians.id"), nullable=False, index=True)

    # Trade details
    ticker = Column(String(20), nullable=False, index=True)
    asset_name = Column(String(500))
    transaction_type = Column(Enum(TransactionType), nullable=False, index=True)
    transaction_date = Column(Date, nullable=False, index=True)
    disclosure_date = Column(Date, index=True)

    # Amount ranges (House reports ranges, Senate can be specific)
    amount_min = Column(Float)
    amount_max = Column(Float)
    amount_exact = Column(Float)

    # Additional details
    owner = Column(String(100))  # Self, Spouse, Joint, Child
    asset_type = Column(String(100))  # Stock, Option, Bond, etc.
    comment = Column(Text)

    # Data source tracking
    source = Column(String(50))  # senate_edgar, house_clerk, finnhub, fmp
    source_url = Column(String(1000))
    filing_id = Column(String(255))

    # Price data
    price_at_transaction = Column(Float)
    current_price = Column(Float)

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_amended = Column(Boolean, default=False)

    # Relationships
    politician = relationship("Politician", back_populates="trades")

    __table_args__ = (
        Index('idx_trade_ticker_date', 'ticker', 'transaction_date'),
        Index('idx_trade_politician_date', 'politician_id', 'transaction_date'),
    )


class StockPrice(Base):
    __tablename__ = "stock_prices"

    id = Column(Integer, primary_key=True, index=True)
    ticker = Column(String(20), nullable=False, index=True)
    date = Column(Date, nullable=False, index=True)

    open = Column(Float)
    high = Column(Float)
    low = Column(Float)
    close = Column(Float)
    volume = Column(Integer)

    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index('idx_stock_price_ticker_date', 'ticker', 'date', unique=True),
    )


class PerformanceMetric(Base):
    __tablename__ = "performance_metrics"

    id = Column(Integer, primary_key=True, index=True)
    politician_id = Column(Integer, ForeignKey("politicians.id"), nullable=False, index=True)

    # Time period
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)

    # Performance metrics
    total_trades = Column(Integer, default=0)
    total_purchases = Column(Integer, default=0)
    total_sales = Column(Integer, default=0)
    total_volume = Column(Float, default=0.0)

    # Returns (annualized)
    portfolio_return = Column(Float)
    sp500_return = Column(Float)
    alpha = Column(Float)  # Excess return vs S&P 500

    # Win rate
    winning_trades = Column(Integer, default=0)
    losing_trades = Column(Integer, default=0)
    win_rate = Column(Float)

    # Metadata
    calculated_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    politician = relationship("Politician", back_populates="performance_metrics")

    __table_args__ = (
        Index('idx_performance_politician_date', 'politician_id', 'end_date'),
    )


class TradeCluster(Base):
    __tablename__ = "trade_clusters"

    id = Column(Integer, primary_key=True, index=True)
    ticker = Column(String(20), nullable=False, index=True)

    # Cluster details
    cluster_date = Column(Date, nullable=False, index=True)
    num_politicians = Column(Integer, nullable=False)
    num_trades = Column(Integer, nullable=False)
    total_amount_min = Column(Float)
    total_amount_max = Column(Float)

    # Signal strength
    cluster_score = Column(Float)  # Higher = more politicians in short time
    transaction_type = Column(Enum(TransactionType), nullable=False)

    # Analysis
    sector = Column(String(100))
    detected_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index('idx_cluster_ticker_date', 'ticker', 'cluster_date'),
    )


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)

    # Alert details
    alert_type = Column(String(50), nullable=False)  # trade_cluster, politician_activity, sector_trend
    title = Column(String(500), nullable=False)
    message = Column(Text, nullable=False)

    # Related entities
    ticker = Column(String(20), index=True)
    politician_id = Column(Integer, ForeignKey("politicians.id"))

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    sent_at = Column(DateTime)
    is_sent = Column(Boolean, default=False, index=True)

    __table_args__ = (
        Index('idx_alert_created', 'created_at', 'is_sent'),
    )


class SectorTrend(Base):
    __tablename__ = "sector_trends"

    id = Column(Integer, primary_key=True, index=True)
    sector = Column(String(100), nullable=False, index=True)

    # Time period
    period_start = Column(Date, nullable=False)
    period_end = Column(Date, nullable=False)

    # Metrics
    total_trades = Column(Integer, default=0)
    total_purchases = Column(Integer, default=0)
    total_sales = Column(Integer, default=0)
    net_flow = Column(Float)  # Purchases - Sales

    # Politicians involved
    unique_politicians = Column(Integer, default=0)

    # Analysis
    trend_score = Column(Float)  # Positive = bullish, Negative = bearish
    calculated_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index('idx_sector_trend_period', 'sector', 'period_end'),
    )
