"""
Financial Modeling Prep (FMP) API client for Congressional trading data
API Docs: https://site.financialmodelingprep.com/developer/docs
Endpoints: Senate and House trading data, historical to 2012
"""

import requests
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import logging
from config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class FMPClient:
    """Client for Financial Modeling Prep API"""

    BASE_URL = "https://financialmodelingprep.com/api/v4"

    def __init__(self, api_key: str = None):
        self.api_key = api_key or settings.FMP_API_KEY
        if not self.api_key:
            raise ValueError("FMP API key is required")

        self.session = requests.Session()

    def get_senate_trades(self, symbol: Optional[str] = None) -> List[Dict]:
        """
        Get Senate trading disclosures

        Args:
            symbol: Stock symbol to filter by (optional)

        Returns:
            List of trade dictionaries
        """
        try:
            endpoint = f"{self.BASE_URL}/senate-trading"
            params = {"apikey": self.api_key}

            if symbol:
                params["symbol"] = symbol

            logger.info(f"Fetching Senate trades from FMP")
            response = self.session.get(endpoint, params=params, timeout=30)
            response.raise_for_status()

            data = response.json()

            trades = []
            for trade in data:
                normalized_trade = {
                    "politician_name": f"{trade.get('firstName', '')} {trade.get('lastName', '')}".strip(),
                    "chamber": "senate",
                    "transaction_date": trade.get("transactionDate", ""),
                    "disclosure_date": trade.get("disclosureDate", ""),
                    "ticker": trade.get("ticker", ""),
                    "asset_name": trade.get("assetDescription", ""),
                    "transaction_type": self._normalize_transaction_type(trade.get("type", "")),
                    "amount_min": self._parse_amount_range(trade.get("amount", ""))[0],
                    "amount_max": self._parse_amount_range(trade.get("amount", ""))[1],
                    "owner": trade.get("owner", ""),
                    "asset_type": trade.get("assetType", ""),
                    "comment": trade.get("comment", ""),
                    "source": "fmp",
                    "source_url": trade.get("link", ""),
                }
                trades.append(normalized_trade)

            logger.info(f"Fetched {len(trades)} Senate trades from FMP")
            return trades

        except Exception as e:
            logger.error(f"Error fetching Senate trades from FMP: {e}")
            return []

    def get_house_trades(self, symbol: Optional[str] = None) -> List[Dict]:
        """
        Get House trading disclosures

        Args:
            symbol: Stock symbol to filter by (optional)

        Returns:
            List of trade dictionaries
        """
        try:
            endpoint = f"{self.BASE_URL}/senate-disclosure"  # Note: FMP uses same endpoint
            params = {"apikey": self.api_key}

            if symbol:
                params["symbol"] = symbol

            logger.info(f"Fetching House trades from FMP")
            response = self.session.get(endpoint, params=params, timeout=30)
            response.raise_for_status()

            data = response.json()

            trades = []
            for trade in data:
                # Filter for House members
                if trade.get("house", "").lower() != "house":
                    continue

                normalized_trade = {
                    "politician_name": f"{trade.get('firstName', '')} {trade.get('lastName', '')}".strip(),
                    "chamber": "house",
                    "transaction_date": trade.get("transactionDate", ""),
                    "disclosure_date": trade.get("disclosureDate", ""),
                    "ticker": trade.get("ticker", ""),
                    "asset_name": trade.get("assetDescription", ""),
                    "transaction_type": self._normalize_transaction_type(trade.get("type", "")),
                    "amount_min": self._parse_amount_range(trade.get("amount", ""))[0],
                    "amount_max": self._parse_amount_range(trade.get("amount", ""))[1],
                    "owner": trade.get("owner", ""),
                    "asset_type": trade.get("assetType", ""),
                    "comment": trade.get("comment", ""),
                    "source": "fmp",
                    "source_url": trade.get("link", ""),
                }
                trades.append(normalized_trade)

            logger.info(f"Fetched {len(trades)} House trades from FMP")
            return trades

        except Exception as e:
            logger.error(f"Error fetching House trades from FMP: {e}")
            return []

    def get_stock_price_historical(self, symbol: str, from_date: str, to_date: str) -> List[Dict]:
        """
        Get historical stock prices

        Args:
            symbol: Stock ticker
            from_date: Start date (YYYY-MM-DD)
            to_date: End date (YYYY-MM-DD)

        Returns:
            List of price data dictionaries
        """
        try:
            endpoint = f"{self.BASE_URL}/historical-price-full/{symbol}"
            params = {
                "apikey": self.api_key,
                "from": from_date,
                "to": to_date,
            }

            response = self.session.get(endpoint, params=params, timeout=30)
            response.raise_for_status()

            data = response.json()

            prices = []
            if "historical" in data:
                for price_data in data["historical"]:
                    price = {
                        "ticker": symbol,
                        "date": price_data.get("date", ""),
                        "open": price_data.get("open"),
                        "high": price_data.get("high"),
                        "low": price_data.get("low"),
                        "close": price_data.get("close"),
                        "volume": price_data.get("volume"),
                    }
                    prices.append(price)

            return prices

        except Exception as e:
            logger.error(f"Error fetching historical prices for {symbol}: {e}")
            return []

    def get_company_profile(self, symbol: str) -> Optional[Dict]:
        """Get company profile"""
        try:
            endpoint = f"https://financialmodelingprep.com/api/v3/profile/{symbol}"
            params = {"apikey": self.api_key}

            response = self.session.get(endpoint, params=params, timeout=30)
            response.raise_for_status()

            data = response.json()
            if data and len(data) > 0:
                profile = data[0]
                return {
                    "ticker": profile.get("symbol"),
                    "company_name": profile.get("companyName"),
                    "sector": profile.get("sector"),
                    "industry": profile.get("industry"),
                    "exchange": profile.get("exchange"),
                    "market_cap": profile.get("mktCap"),
                }

            return None

        except Exception as e:
            logger.error(f"Error fetching company profile for {symbol}: {e}")
            return None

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

    def _parse_amount_range(self, amount_str: str) -> tuple:
        """Parse amount range string"""
        import re

        if not amount_str:
            return None, None

        # Remove $ and commas
        amount_str = amount_str.replace("$", "").replace(",", "")

        # Match range: "1001 - 15000"
        match = re.search(r"(\d+)\s*-\s*(\d+)", amount_str)
        if match:
            return float(match.group(1)), float(match.group(2))

        # Match "Over X"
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
    client = FMPClient()
    senate_trades = client.get_senate_trades()
    print(f"Fetched {len(senate_trades)} Senate trades")

    house_trades = client.get_house_trades()
    print(f"Fetched {len(house_trades)} House trades")
