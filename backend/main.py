"""
Main FastAPI application for Congressional Stock Trading Tracker
"""

from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import func, desc, and_
from typing import List, Optional
from datetime import datetime, timedelta

from config import settings
from database import get_db, init_db
from models import (
    Politician, Trade, PerformanceMetric, TradeCluster,
    SectorTrend, Alert, TransactionType, Chamber
)
import schemas
from services.data_processor import DataProcessor, import_trades_from_source
from services.analytics import AnalyticsService

# Initialize FastAPI app
app = FastAPI(
    title="Congressional Stock Trading Tracker",
    description="Track and analyze Congressional stock trading disclosures",
    version="1.0.0",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Startup event
@app.on_event("startup")
async def startup_event():
    """Initialize database on startup"""
    init_db()


# Health check
@app.get("/")
async def root():
    return {
        "message": "Congressional Stock Trading Tracker API",
        "version": "1.0.0",
        "status": "active",
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


# ==================== Politicians ====================

@app.get("/api/politicians", response_model=List[schemas.PoliticianWithStats])
async def get_politicians(
    chamber: Optional[Chamber] = None,
    state: Optional[str] = None,
    party: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Get list of politicians with their stats"""
    query = db.query(Politician)

    # Apply filters
    if chamber:
        query = query.filter(Politician.chamber == chamber)
    if state:
        query = query.filter(Politician.state == state)
    if party:
        query = query.filter(Politician.party == party)

    # Get total count
    total = query.count()

    # Pagination
    offset = (page - 1) * page_size
    politicians = query.offset(offset).limit(page_size).all()

    # Add stats for each politician
    cutoff_30d = datetime.now() - timedelta(days=30)
    result = []

    for politician in politicians:
        total_trades = db.query(func.count(Trade.id)).filter(Trade.politician_id == politician.id).scalar()

        recent_trades = (
            db.query(func.count(Trade.id))
            .filter(
                Trade.politician_id == politician.id,
                Trade.transaction_date >= cutoff_30d,
            )
            .scalar()
        )

        # Get latest performance metrics
        latest_metric = (
            db.query(PerformanceMetric)
            .filter(PerformanceMetric.politician_id == politician.id)
            .order_by(desc(PerformanceMetric.calculated_at))
            .first()
        )

        politician_dict = {
            **politician.__dict__,
            "total_trades": total_trades or 0,
            "recent_trades_30d": recent_trades or 0,
            "portfolio_return": latest_metric.portfolio_return if latest_metric else None,
            "alpha": latest_metric.alpha if latest_metric else None,
        }

        result.append(schemas.PoliticianWithStats(**politician_dict))

    return result


@app.get("/api/politicians/{politician_id}", response_model=schemas.Politician)
async def get_politician(politician_id: int, db: Session = Depends(get_db)):
    """Get politician by ID"""
    politician = db.query(Politician).filter(Politician.id == politician_id).first()
    if not politician:
        raise HTTPException(status_code=404, detail="Politician not found")
    return politician


# ==================== Trades ====================

@app.get("/api/trades", response_model=List[schemas.Trade])
async def get_trades(
    politician_id: Optional[int] = None,
    ticker: Optional[str] = None,
    transaction_type: Optional[TransactionType] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    chamber: Optional[Chamber] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Get trades with filters"""
    query = db.query(Trade).join(Politician)

    # Apply filters
    if politician_id:
        query = query.filter(Trade.politician_id == politician_id)
    if ticker:
        query = query.filter(Trade.ticker == ticker.upper())
    if transaction_type:
        query = query.filter(Trade.transaction_type == transaction_type)
    if chamber:
        query = query.filter(Politician.chamber == chamber)

    if start_date:
        try:
            start_dt = datetime.strptime(start_date, "%Y-%m-%d")
            query = query.filter(Trade.transaction_date >= start_dt)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid start_date format. Use YYYY-MM-DD")

    if end_date:
        try:
            end_dt = datetime.strptime(end_date, "%Y-%m-%d")
            query = query.filter(Trade.transaction_date <= end_dt)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid end_date format. Use YYYY-MM-DD")

    # Order by transaction date (newest first)
    query = query.order_by(desc(Trade.transaction_date))

    # Pagination
    offset = (page - 1) * page_size
    trades = query.offset(offset).limit(page_size).all()

    return trades


@app.get("/api/trades/{trade_id}", response_model=schemas.Trade)
async def get_trade(trade_id: int, db: Session = Depends(get_db)):
    """Get trade by ID"""
    trade = db.query(Trade).filter(Trade.id == trade_id).first()
    if not trade:
        raise HTTPException(status_code=404, detail="Trade not found")
    return trade


# ==================== Performance Metrics ====================

@app.get("/api/performance", response_model=List[schemas.PerformanceMetric])
async def get_performance_metrics(
    politician_id: Optional[int] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Get performance metrics"""
    query = db.query(PerformanceMetric)

    if politician_id:
        query = query.filter(PerformanceMetric.politician_id == politician_id)

    query = query.order_by(desc(PerformanceMetric.calculated_at))

    offset = (page - 1) * page_size
    metrics = query.offset(offset).limit(page_size).all()

    return metrics


@app.post("/api/performance/calculate/{politician_id}")
async def calculate_performance(
    politician_id: int,
    days: int = Query(90, ge=1),
    db: Session = Depends(get_db),
):
    """Calculate performance metrics for a politician"""
    politician = db.query(Politician).filter(Politician.id == politician_id).first()
    if not politician:
        raise HTTPException(status_code=404, detail="Politician not found")

    analytics = AnalyticsService(db)
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)

    metric = analytics.calculate_politician_performance(politician_id, start_date, end_date)

    if not metric:
        raise HTTPException(status_code=404, detail="No trades found for this politician in the specified period")

    return {"message": "Performance calculated", "metric": metric}


# ==================== Trade Clusters ====================

@app.get("/api/clusters", response_model=List[schemas.TradeCluster])
async def get_trade_clusters(
    ticker: Optional[str] = None,
    min_score: Optional[float] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Get trade clusters"""
    query = db.query(TradeCluster)

    if ticker:
        query = query.filter(TradeCluster.ticker == ticker.upper())
    if min_score:
        query = query.filter(TradeCluster.cluster_score >= min_score)

    query = query.order_by(desc(TradeCluster.detected_at))

    offset = (page - 1) * page_size
    clusters = query.offset(offset).limit(page_size).all()

    return clusters


@app.post("/api/clusters/detect")
async def detect_clusters(
    lookback_days: int = Query(7, ge=1),
    min_politicians: int = Query(3, ge=2),
    db: Session = Depends(get_db),
):
    """Detect new trade clusters"""
    analytics = AnalyticsService(db)
    clusters = analytics.detect_trade_clusters(lookback_days, min_politicians)

    return {
        "message": f"Detected {len(clusters)} trade clusters",
        "clusters": len(clusters),
    }


# ==================== Sector Trends ====================

@app.get("/api/sectors", response_model=List[schemas.SectorTrend])
async def get_sector_trends(
    sector: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Get sector trends"""
    query = db.query(SectorTrend)

    if sector:
        query = query.filter(SectorTrend.sector == sector)

    query = query.order_by(desc(SectorTrend.calculated_at))

    offset = (page - 1) * page_size
    trends = query.offset(offset).limit(page_size).all()

    return trends


@app.post("/api/sectors/analyze")
async def analyze_sectors(
    period_days: int = Query(30, ge=1),
    db: Session = Depends(get_db),
):
    """Analyze sector trends"""
    analytics = AnalyticsService(db)
    trends = analytics.analyze_sector_trends(period_days)

    return {
        "message": f"Analyzed {len(trends)} sector trends",
        "trends": len(trends),
    }


# ==================== Alerts ====================

@app.get("/api/alerts", response_model=List[schemas.Alert])
async def get_alerts(
    alert_type: Optional[str] = None,
    is_sent: Optional[bool] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Get alerts"""
    query = db.query(Alert)

    if alert_type:
        query = query.filter(Alert.alert_type == alert_type)
    if is_sent is not None:
        query = query.filter(Alert.is_sent == is_sent)

    query = query.order_by(desc(Alert.created_at))

    offset = (page - 1) * page_size
    alerts = query.offset(offset).limit(page_size).all()

    return alerts


# ==================== Dashboard ====================

@app.get("/api/dashboard", response_model=schemas.DashboardStats)
async def get_dashboard_stats(db: Session = Depends(get_db)):
    """Get dashboard statistics"""
    # Total counts
    total_politicians = db.query(func.count(Politician.id)).scalar()
    total_trades = db.query(func.count(Trade.id)).scalar()

    # Recent trades (last 30 days)
    cutoff_30d = datetime.now() - timedelta(days=30)
    trades_last_30d = (
        db.query(func.count(Trade.id))
        .filter(Trade.transaction_date >= cutoff_30d)
        .scalar()
    )

    # Top clusters
    top_clusters = (
        db.query(TradeCluster)
        .order_by(desc(TradeCluster.cluster_score))
        .limit(10)
        .all()
    )

    # Trending sectors
    trending_sectors = (
        db.query(SectorTrend)
        .order_by(desc(SectorTrend.trend_score))
        .limit(10)
        .all()
    )

    # Recent alerts
    recent_alerts = (
        db.query(Alert)
        .filter(Alert.is_sent == False)
        .order_by(desc(Alert.created_at))
        .limit(10)
        .all()
    )

    return {
        "total_politicians": total_politicians or 0,
        "total_trades": total_trades or 0,
        "trades_last_30d": trades_last_30d or 0,
        "top_clusters": top_clusters,
        "trending_sectors": trending_sectors,
        "recent_alerts": recent_alerts,
    }


# ==================== Data Import ====================

@app.post("/api/import/{source}")
async def import_data(
    source: str,
    db: Session = Depends(get_db),
):
    """Import data from a source (finnhub, fmp, senate_edgar, house_clerk)"""
    valid_sources = ["finnhub", "fmp", "senate_edgar", "house_clerk"]

    if source not in valid_sources:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid source. Valid sources: {', '.join(valid_sources)}",
        )

    try:
        stats = import_trades_from_source(db, source)
        return {
            "message": f"Data imported from {source}",
            "stats": stats,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Import failed: {str(e)}")


# ==================== Search & Analytics ====================

@app.get("/api/search/politicians")
async def search_politicians(
    q: str = Query(..., min_length=2),
    db: Session = Depends(get_db),
):
    """Search politicians by name"""
    politicians = (
        db.query(Politician)
        .filter(Politician.name.ilike(f"%{q}%"))
        .limit(20)
        .all()
    )
    return politicians


@app.get("/api/analytics/top-performers")
async def get_top_performers(
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
):
    """Get top performing politicians"""
    analytics = AnalyticsService(db)
    return analytics.get_top_performers(limit)


@app.get("/api/analytics/trending-tickers")
async def get_trending_tickers(
    days: int = Query(7, ge=1),
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
):
    """Get trending tickers"""
    analytics = AnalyticsService(db)
    return analytics.get_trending_tickers(days, limit)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=settings.DEBUG,
    )
