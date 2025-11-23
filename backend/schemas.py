from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import date, datetime
from models import TransactionType, Chamber


# Politician Schemas
class PoliticianBase(BaseModel):
    name: str
    chamber: Chamber
    state: Optional[str] = None
    party: Optional[str] = None


class PoliticianCreate(PoliticianBase):
    pass


class Politician(PoliticianBase):
    id: int
    normalized_name: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


# Trade Schemas
class TradeBase(BaseModel):
    ticker: str
    asset_name: Optional[str] = None
    transaction_type: TransactionType
    transaction_date: date
    disclosure_date: Optional[date] = None
    amount_min: Optional[float] = None
    amount_max: Optional[float] = None
    amount_exact: Optional[float] = None
    owner: Optional[str] = None
    asset_type: Optional[str] = None
    comment: Optional[str] = None


class TradeCreate(TradeBase):
    politician_id: int
    source: str
    source_url: Optional[str] = None
    filing_id: Optional[str] = None


class Trade(TradeBase):
    id: int
    politician_id: int
    price_at_transaction: Optional[float] = None
    current_price: Optional[float] = None
    source: str
    created_at: datetime
    politician: Politician

    class Config:
        from_attributes = True


# Performance Metrics
class PerformanceMetric(BaseModel):
    id: int
    politician_id: int
    start_date: date
    end_date: date
    total_trades: int
    total_purchases: int
    total_sales: int
    portfolio_return: Optional[float] = None
    sp500_return: Optional[float] = None
    alpha: Optional[float] = None
    win_rate: Optional[float] = None
    calculated_at: datetime

    class Config:
        from_attributes = True


# Trade Cluster
class TradeCluster(BaseModel):
    id: int
    ticker: str
    cluster_date: date
    num_politicians: int
    num_trades: int
    total_amount_min: Optional[float] = None
    total_amount_max: Optional[float] = None
    cluster_score: float
    transaction_type: TransactionType
    sector: Optional[str] = None
    detected_at: datetime

    class Config:
        from_attributes = True


# Sector Trend
class SectorTrend(BaseModel):
    id: int
    sector: str
    period_start: date
    period_end: date
    total_trades: int
    total_purchases: int
    total_sales: int
    net_flow: Optional[float] = None
    unique_politicians: int
    trend_score: Optional[float] = None
    calculated_at: datetime

    class Config:
        from_attributes = True


# Alert
class Alert(BaseModel):
    id: int
    alert_type: str
    title: str
    message: str
    ticker: Optional[str] = None
    politician_id: Optional[int] = None
    created_at: datetime
    is_sent: bool

    class Config:
        from_attributes = True


# Response Models
class PaginatedResponse(BaseModel):
    items: List
    total: int
    page: int
    page_size: int
    total_pages: int


class TradeResponse(BaseModel):
    trades: List[Trade]
    total: int
    page: int
    page_size: int


class PoliticianWithStats(Politician):
    total_trades: int = 0
    recent_trades_30d: int = 0
    portfolio_return: Optional[float] = None
    alpha: Optional[float] = None


class DashboardStats(BaseModel):
    total_politicians: int
    total_trades: int
    trades_last_30d: int
    top_clusters: List[TradeCluster]
    trending_sectors: List[SectorTrend]
    recent_alerts: List[Alert]
