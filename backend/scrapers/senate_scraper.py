"""
Senate EDGAR scraper for Congressional stock trading data
Source: https://efdsearch.senate.gov/search/
"""

import time
import re
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from bs4 import BeautifulSoup
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SenateScraper:
    """Scraper for Senate EDGAR financial disclosures"""

    BASE_URL = "https://efdsearch.senate.gov/search/"

    def __init__(self, headless: bool = True):
        self.headless = headless
        self.driver = None

    def setup_driver(self):
        """Initialize Selenium WebDriver"""
        chrome_options = Options()
        if self.headless:
            chrome_options.add_argument("--headless")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-gpu")

        self.driver = webdriver.Chrome(options=chrome_options)
        logger.info("Selenium WebDriver initialized")

    def close_driver(self):
        """Close the WebDriver"""
        if self.driver:
            self.driver.quit()
            logger.info("Selenium WebDriver closed")

    def scrape_periodic_transactions(
        self, start_date: Optional[datetime] = None, end_date: Optional[datetime] = None
    ) -> List[Dict]:
        """
        Scrape periodic transaction reports (PTRs) from Senate EDGAR

        Args:
            start_date: Start date for search (default: 30 days ago)
            end_date: End date for search (default: today)

        Returns:
            List of trade dictionaries
        """
        if not start_date:
            start_date = datetime.now() - timedelta(days=30)
        if not end_date:
            end_date = datetime.now()

        try:
            self.setup_driver()

            logger.info(f"Navigating to {self.BASE_URL}")
            self.driver.get(self.BASE_URL)

            # Wait for page to load
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.ID, "agree_statement"))
            )

            # Accept agreement if present
            try:
                agree_button = self.driver.find_element(By.ID, "agree_statement")
                agree_button.click()
                time.sleep(1)
            except:
                pass

            # Select report type: Periodic Transaction Report
            report_type_dropdown = self.driver.find_element(By.NAME, "report_type")
            report_type_dropdown.send_keys("Periodic Transaction Report")

            # Set date range
            start_date_input = self.driver.find_element(By.NAME, "fromDate")
            start_date_input.clear()
            start_date_input.send_keys(start_date.strftime("%m/%d/%Y"))

            end_date_input = self.driver.find_element(By.NAME, "toDate")
            end_date_input.clear()
            end_date_input.send_keys(end_date.strftime("%m/%d/%Y"))

            # Submit search
            search_button = self.driver.find_element(By.XPATH, "//button[contains(text(), 'Search')]")
            search_button.click()

            # Wait for results
            time.sleep(3)

            # Parse results
            trades = self._parse_search_results()

            logger.info(f"Scraped {len(trades)} trades from Senate EDGAR")
            return trades

        except Exception as e:
            logger.error(f"Error scraping Senate EDGAR: {e}")
            return []

        finally:
            self.close_driver()

    def _parse_search_results(self) -> List[Dict]:
        """Parse search results page for filing links"""
        trades = []

        try:
            # Get page source
            soup = BeautifulSoup(self.driver.page_source, "html.parser")

            # Find all filing rows
            results_table = soup.find("table", {"class": "table"})
            if not results_table:
                logger.warning("No results table found")
                return trades

            rows = results_table.find_all("tr")[1:]  # Skip header

            for row in rows:
                cols = row.find_all("td")
                if len(cols) < 4:
                    continue

                # Extract filing info
                senator_name = cols[0].text.strip()
                report_type = cols[1].text.strip()
                filing_date = cols[2].text.strip()

                # Get detail link
                detail_link = cols[3].find("a")
                if detail_link:
                    detail_url = detail_link.get("href")
                    if not detail_url.startswith("http"):
                        detail_url = f"https://efdsearch.senate.gov{detail_url}"

                    # Parse individual filing
                    filing_trades = self._parse_filing_detail(detail_url, senator_name, filing_date)
                    trades.extend(filing_trades)

                    time.sleep(0.5)  # Rate limiting

        except Exception as e:
            logger.error(f"Error parsing search results: {e}")

        return trades

    def _parse_filing_detail(self, url: str, senator_name: str, filing_date: str) -> List[Dict]:
        """Parse individual filing detail page"""
        trades = []

        try:
            self.driver.get(url)
            time.sleep(2)

            soup = BeautifulSoup(self.driver.page_source, "html.parser")

            # Find transaction section
            transaction_section = soup.find("h3", text=re.compile("Transactions", re.IGNORECASE))
            if not transaction_section:
                return trades

            # Find transaction table
            transaction_table = transaction_section.find_next("table")
            if not transaction_table:
                return trades

            rows = transaction_table.find_all("tr")[1:]  # Skip header

            for row in rows:
                cols = row.find_all("td")
                if len(cols) < 7:
                    continue

                trade = {
                    "politician_name": senator_name,
                    "chamber": "senate",
                    "transaction_date": self._parse_date(cols[0].text.strip()),
                    "owner": cols[1].text.strip(),
                    "ticker": self._extract_ticker(cols[2].text.strip()),
                    "asset_name": cols[2].text.strip(),
                    "asset_type": cols[3].text.strip(),
                    "transaction_type": self._normalize_transaction_type(cols[4].text.strip()),
                    "amount_range": cols[5].text.strip(),
                    "comment": cols[6].text.strip() if len(cols) > 6 else "",
                    "source": "senate_edgar",
                    "source_url": url,
                    "disclosure_date": self._parse_date(filing_date),
                }

                # Parse amount range
                amount_min, amount_max = self._parse_amount_range(trade["amount_range"])
                trade["amount_min"] = amount_min
                trade["amount_max"] = amount_max

                trades.append(trade)

        except Exception as e:
            logger.error(f"Error parsing filing detail: {e}")

        return trades

    def _extract_ticker(self, asset_text: str) -> str:
        """Extract ticker symbol from asset text"""
        # Look for ticker in parentheses
        match = re.search(r'\(([A-Z]{1,5})\)', asset_text)
        if match:
            return match.group(1)

        # Look for standalone ticker
        words = asset_text.split()
        for word in words:
            if word.isupper() and 1 <= len(word) <= 5:
                return word

        return ""

    def _normalize_transaction_type(self, transaction_type: str) -> str:
        """Normalize transaction type"""
        transaction_type = transaction_type.lower()
        if "purchase" in transaction_type or "buy" in transaction_type:
            return "purchase"
        elif "sale" in transaction_type or "sell" in transaction_type:
            return "sale"
        elif "exchange" in transaction_type:
            return "exchange"
        else:
            return transaction_type

    def _parse_amount_range(self, amount_str: str) -> tuple:
        """Parse amount range string"""
        # Remove $ and commas
        amount_str = amount_str.replace("$", "").replace(",", "")

        # Match patterns like "$1,001 - $15,000"
        match = re.search(r'(\d+)\s*-\s*(\d+)', amount_str)
        if match:
            return float(match.group(1)), float(match.group(2))

        # Match patterns like "Over $50,000,000"
        match = re.search(r'Over\s+(\d+)', amount_str, re.IGNORECASE)
        if match:
            min_val = float(match.group(1))
            return min_val, min_val * 2

        # Try to extract single number
        match = re.search(r'(\d+)', amount_str)
        if match:
            val = float(match.group(1))
            return val, val

        return None, None

    def _parse_date(self, date_str: str) -> Optional[str]:
        """Parse date string to YYYY-MM-DD format"""
        try:
            # Try MM/DD/YYYY format
            dt = datetime.strptime(date_str, "%m/%d/%Y")
            return dt.strftime("%Y-%m-%d")
        except:
            try:
                # Try other common formats
                dt = datetime.strptime(date_str, "%Y-%m-%d")
                return dt.strftime("%Y-%m-%d")
            except:
                return None


# Example usage
if __name__ == "__main__":
    scraper = SenateScraper(headless=True)
    trades = scraper.scrape_periodic_transactions()
    print(f"Scraped {len(trades)} trades")
    if trades:
        print("Sample trade:", trades[0])
