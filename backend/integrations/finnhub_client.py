"""
Finnhub API client for Congressional trading data and stock prices
API Docs: https://finnhub.io/docs/api/congressional-trading
"""

import finnhub
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import logging
from config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class FinnhubClient:
    """Client for Finnhub API"""

    def __init__(self, api_key: str = None):
        self.api_key = api_key or settings.FINNHUB_API_KEY
        if not self.api_key:
            raise ValueError("Finnhub API key is required")

        self.client = finnhub.Client(api_key=self.api_key)

    def get_congressional_trades(
        self, symbol: Optional[str] = None, from_date: Optional[str] = None, to_date: Optional[str] = None
    ) -> List[Dict]:
        """
        Get congressional trading data from Finnhub

        Args:
            symbol: Stock symbol to filter by (optional)
            from_date: Start date in YYYY-MM-DD format
            to_date: End date in YYYY-MM-DD format

        Returns:
            List of trade dictionaries
        """
        try:
            # Set default date range (last 30 days)
            if not from_date:
                from_date = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
            if not to_date:
                to_date = datetime.now().strftime("%Y-%m-%d")

            logger.info(f"Fetching congressional trades from Finnhub: {from_date} to {to_date}")

            # Call Finnhub API
            response = self.client.congress_trading(
                symbol=symbol or "",
                from_date=from_date,
                to_date=to_date
            )

            trades = []
            if response and "data" in response:
                for trade in response["data"]:
                    normalized_trade = {
                        "politician_name": trade.get("name", ""),
                        "chamber": self._normalize_chamber(trade.get("house", "")),
                        "transaction_date": trade.get("transactionDate", ""),
                        "disclosure_date": trade.get("filingDate", ""),
                        "ticker": trade.get("symbol", ""),
                        "asset_name": trade.get("assetDescription", ""),
                        "transaction_type": self._normalize_transaction_type(trade.get("type", "")),
                        "amount_min": self._parse_amount(trade.get("amount", ""))[0],
                        "amount_max": self._parse_amount(trade.get("amount", ""))[1],
                        "owner": trade.get("owner", ""),
                        "source": "finnhub",
                        "source_url": f"https://finnhub.io/api/v1/congress-trading",
                    }
                    trades.append(normalized_trade)

            logger.info(f"Fetched {len(trades)} trades from Finnhub")
            return trades

        except Exception as e:
            logger.error(f"Error fetching congressional trades from Finnhub: {e}")
            return []

    def get_stock_price(self, symbol: str, date: str) -> Optional[float]:
        """
        Get stock price for a specific date

        Args:
            symbol: Stock ticker symbol
            date: Date in YYYY-MM-DD format

        Returns:
            Closing price or None
        """
        try:
            # Convert date to timestamp
            dt = datetime.strptime(date, "%Y-%m-%d")
            start_timestamp = int(dt.timestamp())
            end_timestamp = start_timestamp + 86400  # Add 1 day

            # Get candle data
            response = self.client.stock_candles(
                symbol, "D", start_timestamp, end_timestamp
            )

            if response and response.get("s") == "ok" and response.get("c"):
                return response["c"][0]  # Closing price

            return None

        except Exception as e:
            logger.error(f"Error fetching stock price for {symbol} on {date}: {e}")
            return None

    def get_stock_candles(
        self, symbol: str, from_date: str, to_date: str, resolution: str = "D"
    ) -> List[Dict]:
        """
        Get historical stock candles (OHLCV data)

        Args:
            symbol: Stock ticker
            from_date: Start date (YYYY-MM-DD)
            to_date: End date (YYYY-MM-DD)
            resolution: Resolution (D = daily, W = weekly, M = monthly)

        Returns:
            List of candle data dictionaries
        """
        try:
            # Convert dates to timestamps
            start_dt = datetime.strptime(from_date, "%Y-%m-%d")
            end_dt = datetime.strptime(to_date, "%Y-%m-%d")

            start_timestamp = int(start_dt.timestamp())
            end_timestamp = int(end_dt.timestamp())

            response = self.client.stock_candles(symbol, resolution, start_timestamp, end_timestamp)

            candles = []
            if response and response.get("s") == "ok":
                timestamps = response.get("t", [])
                opens = response.get("o", [])
                highs = response.get("h", [])
                lows = response.get("l", [])
                closes = response.get("c", [])
                volumes = response.get("v", [])

                for i in range(len(timestamps)):
                    candle = {
                        "date": datetime.fromtimestamp(timestamps[i]).strftime("%Y-%m-%d"),
                        "open": opens[i],
                        "high": highs[i],
                        "low": lows[i],
                        "close": closes[i],
                        "volume": volumes[i],
                    }
                    candles.append(candle)

            return candles

        except Exception as e:
            logger.error(f"Error fetching candles for {symbol}: {e}")
            return []

    def get_company_profile(self, symbol: str) -> Optional[Dict]:
        """Get company profile information"""
        try:
            profile = self.client.company_profile2(symbol=symbol)
            return profile
        except Exception as e:
            logger.error(f"Error fetching company profile for {symbol}: {e}")
            return None

    def _normalize_chamber(self, house: str) -> str:
        """Normalize chamber name"""
        house = house.lower()
        if "senate" in house:
            return "senate"
        elif "house" in house:
            return "house"
        return house

    def _normalize_transaction_type(self, trans_type: str) -> str:
        """Normalize transaction type"""
        trans_type = trans_type.lower()
        if "purchase" in trans_type or "buy" in trans_type:
            return "purchase"
        elif "sale" in trans_type or "sell" in trans_type:
            return "sale"
        elif "exchange" in trans_type:
            return "exchange"
        return trans_type

    def _parse_amount(self, amount_str: str) -> tuple:
        """Parse amount string to min/max values"""
        import re

        if not amount_str:
            return None, None

        # Remove $ and commas
        amount_str = amount_str.replace("$", "").replace(",", "")

        # Match range pattern: "1001 - 15000"
        match = re.search(r"(\d+)\s*-\s*(\d+)", amount_str)
        if match:
            return float(match.group(1)), float(match.group(2))

        # Match "Over X" pattern
        match = re.search(r"Over\s+(\d+)", amount_str, re.IGNORECASE)
        if match:
            min_val = float(match.group(1))
            return min_val, min_val * 2

        # Single number
        match = re.search(r"(\d+)", amount_str)
        if match:
            val = float(match.group(1))
            return val, val

        return None, None


# Example usage
if __name__ == "__main__":
    client = FinnhubClient()
    trades = client.get_congressional_trades()
    print(f"Fetched {len(trades)} trades")
    if trades:
        print("Sample trade:", trades[0])
