"""
Data processing and enrichment service
Handles name normalization, data deduplication, and enrichment
"""

import re
from typing import Dict, Optional, List
from sqlalchemy.orm import Session
from datetime import datetime
import logging

from models import Politician, Trade, StockPrice
from integrations.finnhub_client import FinnhubClient
from integrations.fmp_client import FMPClient

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DataProcessor:
    """Process and enrich congressional trading data"""

    # Name normalization mappings
    NAME_MAPPINGS = {
        "bill": "william",
        "bob": "robert",
        "mike": "michael",
        "jim": "james",
        "tom": "thomas",
        "joe": "joseph",
        "dan": "daniel",
        "dave": "david",
        "steve": "steven",
        "chris": "christopher",
        "matt": "matthew",
        "pat": "patrick",
    }

    SUFFIXES = ["jr", "sr", "ii", "iii", "iv", "v", "esq", "md", "phd"]

    def __init__(self, db: Session):
        self.db = db
        self.finnhub_client = None
        self.fmp_client = None

        # Initialize API clients if keys are available
        try:
            self.finnhub_client = FinnhubClient()
        except:
            logger.warning("Finnhub client not initialized (API key missing)")

        try:
            self.fmp_client = FMPClient()
        except:
            logger.warning("FMP client not initialized (API key missing)")

    def normalize_politician_name(self, full_name: str) -> Dict[str, str]:
        """
        Normalize politician name for deduplication

        Args:
            full_name: Full name string

        Returns:
            Dictionary with normalized_name, first_name, last_name
        """
        # Remove extra whitespace
        name = re.sub(r'\s+', ' ', full_name.strip())

        # Remove titles
        name = re.sub(r'\b(Rep\.|Sen\.|Mr\.|Mrs\.|Ms\.|Dr\.)\s+', '', name, flags=re.IGNORECASE)

        # Split name parts
        parts = name.split()

        if len(parts) < 2:
            return {
                "normalized_name": name.lower(),
                "first_name": name,
                "last_name": "",
            }

        # Remove suffixes
        filtered_parts = []
        for part in parts:
            clean_part = part.replace(",", "").replace(".", "").lower()
            if clean_part not in self.SUFFIXES:
                filtered_parts.append(part)

        first_name = filtered_parts[0] if filtered_parts else ""
        last_name = " ".join(filtered_parts[1:]) if len(filtered_parts) > 1 else ""

        # Normalize first name (Bill -> William, etc.)
        normalized_first = first_name.lower()
        if normalized_first in self.NAME_MAPPINGS:
            normalized_first = self.NAME_MAPPINGS[normalized_first]

        normalized_name = f"{normalized_first} {last_name.lower()}".strip()

        return {
            "normalized_name": normalized_name,
            "first_name": first_name,
            "last_name": last_name,
        }

    def get_or_create_politician(self, trade_data: Dict) -> Optional[Politician]:
        """
        Get existing politician or create new one

        Args:
            trade_data: Dictionary with politician info

        Returns:
            Politician model instance
        """
        politician_name = trade_data.get("politician_name", "")
        chamber = trade_data.get("chamber", "senate")

        if not politician_name:
            logger.warning("No politician name provided")
            return None

        # Normalize name
        name_parts = self.normalize_politician_name(politician_name)
        normalized_name = name_parts["normalized_name"]

        # Check if politician already exists
        politician = (
            self.db.query(Politician)
            .filter(
                Politician.normalized_name == normalized_name,
                Politician.chamber == chamber,
            )
            .first()
        )

        if politician:
            return politician

        # Create new politician
        politician = Politician(
            name=politician_name,
            normalized_name=normalized_name,
            first_name=name_parts["first_name"],
            last_name=name_parts["last_name"],
            chamber=chamber,
            state=trade_data.get("state"),
            party=trade_data.get("party"),
        )

        self.db.add(politician)
        self.db.commit()
        self.db.refresh(politician)

        logger.info(f"Created new politician: {politician_name}")
        return politician

    def deduplicate_trade(self, trade_data: Dict, politician_id: int) -> bool:
        """
        Check if trade already exists in database

        Args:
            trade_data: Trade data dictionary
            politician_id: Politician ID

        Returns:
            True if duplicate exists, False otherwise
        """
        existing_trade = (
            self.db.query(Trade)
            .filter(
                Trade.politician_id == politician_id,
                Trade.ticker == trade_data.get("ticker", ""),
                Trade.transaction_date == trade_data.get("transaction_date"),
                Trade.transaction_type == trade_data.get("transaction_type"),
            )
            .first()
        )

        return existing_trade is not None

    def enrich_trade_with_price(self, trade: Trade) -> Trade:
        """
        Enrich trade with stock price data

        Args:
            trade: Trade model instance

        Returns:
            Enriched Trade instance
        """
        if not trade.ticker or not trade.transaction_date:
            return trade

        try:
            # Try to get price from database first
            stock_price = (
                self.db.query(StockPrice)
                .filter(
                    StockPrice.ticker == trade.ticker,
                    StockPrice.date == trade.transaction_date,
                )
                .first()
            )

            if stock_price:
                trade.price_at_transaction = stock_price.close
            elif self.finnhub_client:
                # Fetch from API
                date_str = trade.transaction_date.strftime("%Y-%m-%d")
                price = self.finnhub_client.get_stock_price(trade.ticker, date_str)

                if price:
                    trade.price_at_transaction = price

                    # Save to database
                    stock_price = StockPrice(
                        ticker=trade.ticker,
                        date=trade.transaction_date,
                        close=price,
                    )
                    self.db.add(stock_price)

            self.db.commit()

        except Exception as e:
            logger.error(f"Error enriching trade with price: {e}")

        return trade

    def process_trade_batch(self, trades_data: List[Dict]) -> Dict[str, int]:
        """
        Process a batch of trades

        Args:
            trades_data: List of trade dictionaries

        Returns:
            Dictionary with processing stats
        """
        stats = {
            "total": len(trades_data),
            "created": 0,
            "duplicates": 0,
            "errors": 0,
        }

        for trade_data in trades_data:
            try:
                # Get or create politician
                politician = self.get_or_create_politician(trade_data)
                if not politician:
                    stats["errors"] += 1
                    continue

                # Check for duplicates
                if self.deduplicate_trade(trade_data, politician.id):
                    stats["duplicates"] += 1
                    continue

                # Create trade
                trade = Trade(
                    politician_id=politician.id,
                    ticker=trade_data.get("ticker", "").upper(),
                    asset_name=trade_data.get("asset_name"),
                    transaction_type=trade_data.get("transaction_type"),
                    transaction_date=self._parse_date(trade_data.get("transaction_date")),
                    disclosure_date=self._parse_date(trade_data.get("disclosure_date")),
                    amount_min=trade_data.get("amount_min"),
                    amount_max=trade_data.get("amount_max"),
                    amount_exact=trade_data.get("amount_exact"),
                    owner=trade_data.get("owner"),
                    asset_type=trade_data.get("asset_type", "Stock"),
                    comment=trade_data.get("comment"),
                    source=trade_data.get("source"),
                    source_url=trade_data.get("source_url"),
                    filing_id=trade_data.get("filing_id"),
                )

                self.db.add(trade)
                self.db.commit()

                # Enrich with price data
                if trade.ticker:
                    self.enrich_trade_with_price(trade)

                stats["created"] += 1

            except Exception as e:
                logger.error(f"Error processing trade: {e}")
                stats["errors"] += 1
                self.db.rollback()

        logger.info(f"Processed {stats['total']} trades: {stats['created']} created, {stats['duplicates']} duplicates, {stats['errors']} errors")
        return stats

    def _parse_date(self, date_str: Optional[str]) -> Optional[datetime]:
        """Parse date string to datetime object"""
        if not date_str:
            return None

        try:
            # Try YYYY-MM-DD format
            return datetime.strptime(date_str, "%Y-%m-%d")
        except:
            try:
                # Try MM/DD/YYYY format
                return datetime.strptime(date_str, "%m/%d/%Y")
            except:
                return None


# Utility function for batch import
def import_trades_from_source(db: Session, source: str = "finnhub") -> Dict[str, int]:
    """
    Import trades from a specific source

    Args:
        db: Database session
        source: Data source (finnhub, fmp, senate_edgar, house_clerk)

    Returns:
        Import statistics
    """
    processor = DataProcessor(db)
    trades_data = []

    try:
        if source == "finnhub":
            client = FinnhubClient()
            trades_data = client.get_congressional_trades()

        elif source == "fmp":
            client = FMPClient()
            senate_trades = client.get_senate_trades()
            house_trades = client.get_house_trades()
            trades_data = senate_trades + house_trades

        elif source == "senate_edgar":
            from scrapers.senate_scraper import SenateScraper
            scraper = SenateScraper(headless=True)
            trades_data = scraper.scrape_periodic_transactions()

        elif source == "house_clerk":
            from scrapers.house_scraper import HouseScraper
            scraper = HouseScraper()
            trades_data = scraper.scrape_periodic_transactions()

        else:
            raise ValueError(f"Unknown source: {source}")

        # Process the trades
        stats = processor.process_trade_batch(trades_data)
        return stats

    except Exception as e:
        logger.error(f"Error importing trades from {source}: {e}")
        return {"total": 0, "created": 0, "duplicates": 0, "errors": 1}
