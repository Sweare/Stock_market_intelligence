"""
Analytics service for performance tracking, clustering, and sector analysis
"""

from sqlalchemy.orm import Session
from sqlalchemy import func, and_, desc
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import logging

from models import (
    Trade, Politician, PerformanceMetric, TradeCluster,
    SectorTrend, StockPrice, TransactionType, Alert
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AnalyticsService:
    """Service for analyzing congressional trading data"""

    # Sector mappings (simplified - in production, use proper sector API)
    SECTOR_KEYWORDS = {
        "Technology": ["tech", "software", "cloud", "data", "cyber", "semiconductor"],
        "Healthcare": ["pharma", "biotech", "health", "medical", "drug"],
        "Finance": ["bank", "financial", "insurance", "capital", "invest"],
        "Energy": ["oil", "gas", "energy", "solar", "renewable", "power"],
        "Consumer": ["retail", "consumer", "ecommerce", "food", "beverage"],
        "Industrial": ["manufacturing", "industrial", "aerospace", "defense"],
        "Real Estate": ["real estate", "reit", "property"],
        "Utilities": ["utility", "electric", "water"],
    }

    def __init__(self, db: Session):
        self.db = db

    def calculate_politician_performance(
        self, politician_id: int, start_date: datetime, end_date: datetime
    ) -> Optional[PerformanceMetric]:
        """
        Calculate performance metrics for a politician

        Args:
            politician_id: Politician ID
            start_date: Start date for calculation
            end_date: End date for calculation

        Returns:
            PerformanceMetric instance
        """
        # Get all trades in the period
        trades = (
            self.db.query(Trade)
            .filter(
                Trade.politician_id == politician_id,
                Trade.transaction_date >= start_date,
                Trade.transaction_date <= end_date,
            )
            .all()
        )

        if not trades:
            return None

        # Calculate basic stats
        total_trades = len(trades)
        total_purchases = sum(1 for t in trades if t.transaction_type == TransactionType.PURCHASE)
        total_sales = sum(1 for t in trades if t.transaction_type == TransactionType.SALE)

        # Calculate total volume (using mid-point of ranges)
        total_volume = 0.0
        for trade in trades:
            if trade.amount_exact:
                total_volume += trade.amount_exact
            elif trade.amount_min and trade.amount_max:
                total_volume += (trade.amount_min + trade.amount_max) / 2

        # Calculate returns (simplified - in production, use proper portfolio tracking)
        winning_trades = 0
        losing_trades = 0
        total_return = 0.0

        for trade in trades:
            if not trade.price_at_transaction or not trade.current_price:
                continue

            if trade.transaction_type == TransactionType.PURCHASE:
                # For purchases, compare current price to purchase price
                return_pct = (trade.current_price - trade.price_at_transaction) / trade.price_at_transaction
                total_return += return_pct

                if return_pct > 0:
                    winning_trades += 1
                else:
                    losing_trades += 1

            elif trade.transaction_type == TransactionType.SALE:
                # For sales, we'd need the original purchase price
                # Simplified: assume sale was profitable if price went down after sale
                pass

        # Calculate metrics
        portfolio_return = total_return / total_trades if total_trades > 0 else 0
        win_rate = winning_trades / (winning_trades + losing_trades) if (winning_trades + losing_trades) > 0 else 0

        # Create performance metric
        metric = PerformanceMetric(
            politician_id=politician_id,
            start_date=start_date,
            end_date=end_date,
            total_trades=total_trades,
            total_purchases=total_purchases,
            total_sales=total_sales,
            total_volume=total_volume,
            portfolio_return=portfolio_return,
            sp500_return=0.10,  # Placeholder - would fetch actual S&P 500 return
            alpha=portfolio_return - 0.10,  # Excess return vs benchmark
            winning_trades=winning_trades,
            losing_trades=losing_trades,
            win_rate=win_rate,
        )

        self.db.add(metric)
        self.db.commit()
        self.db.refresh(metric)

        return metric

    def detect_trade_clusters(
        self, lookback_days: int = 7, min_politicians: int = 3
    ) -> List[TradeCluster]:
        """
        Detect clusters of politicians trading the same stock

        Args:
            lookback_days: Days to look back for clustering
            min_politicians: Minimum number of politicians for a cluster

        Returns:
            List of TradeCluster instances
        """
        cutoff_date = datetime.now() - timedelta(days=lookback_days)

        # Query for recent trades grouped by ticker and transaction type
        clusters_data = (
            self.db.query(
                Trade.ticker,
                Trade.transaction_type,
                func.count(func.distinct(Trade.politician_id)).label("num_politicians"),
                func.count(Trade.id).label("num_trades"),
                func.min(Trade.transaction_date).label("first_trade"),
                func.max(Trade.transaction_date).label("last_trade"),
                func.sum(Trade.amount_min).label("total_min"),
                func.sum(Trade.amount_max).label("total_max"),
            )
            .filter(Trade.transaction_date >= cutoff_date)
            .group_by(Trade.ticker, Trade.transaction_type)
            .having(func.count(func.distinct(Trade.politician_id)) >= min_politicians)
            .all()
        )

        clusters = []
        for data in clusters_data:
            # Calculate cluster score (more politicians + shorter time = higher score)
            time_span = (data.last_trade - data.first_trade).days + 1
            cluster_score = data.num_politicians / max(time_span, 1) * 10

            # Get sector (simplified)
            sector = self._guess_sector(data.ticker)

            # Check if cluster already exists
            existing = (
                self.db.query(TradeCluster)
                .filter(
                    TradeCluster.ticker == data.ticker,
                    TradeCluster.transaction_type == data.transaction_type,
                    TradeCluster.cluster_date == data.last_trade,
                )
                .first()
            )

            if existing:
                continue

            cluster = TradeCluster(
                ticker=data.ticker,
                cluster_date=data.last_trade,
                num_politicians=data.num_politicians,
                num_trades=data.num_trades,
                total_amount_min=data.total_min,
                total_amount_max=data.total_max,
                cluster_score=cluster_score,
                transaction_type=data.transaction_type,
                sector=sector,
            )

            self.db.add(cluster)
            clusters.append(cluster)

            # Create alert for significant clusters
            if cluster_score > 5:  # Threshold for alerting
                alert = Alert(
                    alert_type="trade_cluster",
                    title=f"Trade Cluster Detected: {data.ticker}",
                    message=f"{data.num_politicians} politicians {data.transaction_type} {data.ticker} in the last {time_span} days",
                    ticker=data.ticker,
                )
                self.db.add(alert)

        self.db.commit()

        logger.info(f"Detected {len(clusters)} trade clusters")
        return clusters

    def analyze_sector_trends(
        self, period_days: int = 30
    ) -> List[SectorTrend]:
        """
        Analyze trading trends by sector

        Args:
            period_days: Number of days to analyze

        Returns:
            List of SectorTrend instances
        """
        start_date = datetime.now() - timedelta(days=period_days)
        end_date = datetime.now()

        # Get all trades in the period
        trades = (
            self.db.query(Trade)
            .filter(Trade.transaction_date >= start_date)
            .all()
        )

        # Group by sector
        sector_data = {}
        for trade in trades:
            sector = self._guess_sector(trade.ticker)
            if sector not in sector_data:
                sector_data[sector] = {
                    "trades": [],
                    "politicians": set(),
                }

            sector_data[sector]["trades"].append(trade)
            sector_data[sector]["politicians"].add(trade.politician_id)

        # Create sector trends
        trends = []
        for sector, data in sector_data.items():
            trades_list = data["trades"]

            total_purchases = sum(1 for t in trades_list if t.transaction_type == TransactionType.PURCHASE)
            total_sales = sum(1 for t in trades_list if t.transaction_type == TransactionType.SALE)

            # Calculate net flow (simplified)
            purchase_volume = sum(
                (t.amount_min + t.amount_max) / 2 if t.amount_min and t.amount_max else 0
                for t in trades_list if t.transaction_type == TransactionType.PURCHASE
            )
            sale_volume = sum(
                (t.amount_min + t.amount_max) / 2 if t.amount_min and t.amount_max else 0
                for t in trades_list if t.transaction_type == TransactionType.SALE
            )

            net_flow = purchase_volume - sale_volume

            # Calculate trend score (positive = bullish, negative = bearish)
            if total_purchases + total_sales > 0:
                trend_score = (total_purchases - total_sales) / (total_purchases + total_sales) * 100
            else:
                trend_score = 0

            # Check if trend already exists
            existing = (
                self.db.query(SectorTrend)
                .filter(
                    SectorTrend.sector == sector,
                    SectorTrend.period_end == end_date.date(),
                )
                .first()
            )

            if existing:
                continue

            trend = SectorTrend(
                sector=sector,
                period_start=start_date.date(),
                period_end=end_date.date(),
                total_trades=len(trades_list),
                total_purchases=total_purchases,
                total_sales=total_sales,
                net_flow=net_flow,
                unique_politicians=len(data["politicians"]),
                trend_score=trend_score,
            )

            self.db.add(trend)
            trends.append(trend)

            # Create alert for strong trends
            if abs(trend_score) > 50 and len(trades_list) > 5:
                direction = "bullish" if trend_score > 0 else "bearish"
                alert = Alert(
                    alert_type="sector_trend",
                    title=f"Sector Trend Alert: {sector}",
                    message=f"Strong {direction} trend in {sector} sector ({len(trades_list)} trades, {len(data['politicians'])} politicians)",
                )
                self.db.add(alert)

        self.db.commit()

        logger.info(f"Analyzed {len(trends)} sector trends")
        return trends

    def get_top_performers(self, limit: int = 10) -> List[Dict]:
        """Get top performing politicians by alpha"""
        metrics = (
            self.db.query(PerformanceMetric, Politician)
            .join(Politician)
            .order_by(desc(PerformanceMetric.alpha))
            .limit(limit)
            .all()
        )

        return [
            {
                "politician": metric[1],
                "performance": metric[0],
            }
            for metric in metrics
        ]

    def get_trending_tickers(self, days: int = 7, limit: int = 10) -> List[Dict]:
        """Get most traded tickers in the last N days"""
        cutoff_date = datetime.now() - timedelta(days=days)

        results = (
            self.db.query(
                Trade.ticker,
                func.count(Trade.id).label("trade_count"),
                func.count(func.distinct(Trade.politician_id)).label("politician_count"),
            )
            .filter(Trade.transaction_date >= cutoff_date)
            .group_by(Trade.ticker)
            .order_by(desc("trade_count"))
            .limit(limit)
            .all()
        )

        return [
            {
                "ticker": r.ticker,
                "trade_count": r.trade_count,
                "politician_count": r.politician_count,
            }
            for r in results
        ]

    def _guess_sector(self, ticker: str) -> str:
        """Guess sector based on ticker (simplified - use proper API in production)"""
        # This is a very simplified approach
        # In production, use FMP or Finnhub to get actual sector
        for sector, keywords in self.SECTOR_KEYWORDS.items():
            if any(kw in ticker.lower() for kw in keywords):
                return sector

        return "Other"
