"""
House Clerk PDF scraper for Congressional stock trading data
Source: https://disclosures-clerk.house.gov/FinancialDisclosure
"""

import requests
import re
import pdfplumber
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import logging
import io

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class HouseScraper:
    """Scraper for House Clerk financial disclosures"""

    BASE_URL = "https://disclosures-clerk.house.gov"
    SEARCH_URL = f"{BASE_URL}/FinancialDisclosure"

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })

    def scrape_periodic_transactions(
        self, start_date: Optional[datetime] = None, end_date: Optional[datetime] = None, year: int = None
    ) -> List[Dict]:
        """
        Scrape periodic transaction reports (PTRs) from House Clerk

        Args:
            start_date: Start date for search
            end_date: End date for search
            year: Year to search (default: current year)

        Returns:
            List of trade dictionaries
        """
        if not year:
            year = datetime.now().year

        if not start_date:
            start_date = datetime.now() - timedelta(days=30)
        if not end_date:
            end_date = datetime.now()

        logger.info(f"Scraping House disclosures for year {year}")

        try:
            # Get search page
            response = self.session.get(f"{self.SEARCH_URL}?FilingYear={year}")
            response.raise_for_status()

            soup = BeautifulSoup(response.text, "html.parser")

            # Find PTR filing links
            filing_links = self._extract_ptr_links(soup, start_date, end_date)

            trades = []
            for link_info in filing_links:
                pdf_url = link_info["url"]
                member_name = link_info["member"]
                filing_date = link_info["date"]

                logger.info(f"Processing PDF for {member_name}")

                # Download and parse PDF
                pdf_trades = self._parse_ptr_pdf(pdf_url, member_name, filing_date)
                trades.extend(pdf_trades)

            logger.info(f"Scraped {len(trades)} trades from House Clerk")
            return trades

        except Exception as e:
            logger.error(f"Error scraping House Clerk: {e}")
            return []

    def _extract_ptr_links(self, soup: BeautifulSoup, start_date: datetime, end_date: datetime) -> List[Dict]:
        """Extract PTR filing links from search results"""
        links = []

        try:
            # Find table with results
            table = soup.find("table", {"id": "DataTables_Table_0"})
            if not table:
                logger.warning("No results table found")
                return links

            rows = table.find_all("tr")[1:]  # Skip header

            for row in rows:
                cols = row.find_all("td")
                if len(cols) < 4:
                    continue

                # Extract filing info
                member_name = cols[0].text.strip()
                filing_type = cols[1].text.strip()
                filing_date_str = cols[2].text.strip()

                # Only process PTR (Periodic Transaction Report)
                if "PTR" not in filing_type:
                    continue

                # Parse filing date
                try:
                    filing_date = datetime.strptime(filing_date_str, "%m/%d/%Y")
                except:
                    continue

                # Check date range
                if filing_date < start_date or filing_date > end_date:
                    continue

                # Get PDF link
                pdf_link = cols[3].find("a")
                if pdf_link:
                    pdf_url = pdf_link.get("href")
                    if not pdf_url.startswith("http"):
                        pdf_url = f"{self.BASE_URL}{pdf_url}"

                    links.append({
                        "url": pdf_url,
                        "member": member_name,
                        "date": filing_date_str,
                    })

        except Exception as e:
            logger.error(f"Error extracting PTR links: {e}")

        return links

    def _parse_ptr_pdf(self, pdf_url: str, member_name: str, filing_date: str) -> List[Dict]:
        """Parse PTR PDF file for transaction data"""
        trades = []

        try:
            # Download PDF
            response = self.session.get(pdf_url, timeout=30)
            response.raise_for_status()

            # Parse PDF with pdfplumber
            pdf_file = io.BytesIO(response.content)

            with pdfplumber.open(pdf_file) as pdf:
                for page in pdf.pages:
                    text = page.extract_text()

                    if not text:
                        continue

                    # Look for transaction section
                    if "Transaction" not in text and "Purchase" not in text and "Sale" not in text:
                        continue

                    # Extract trades from text
                    page_trades = self._extract_trades_from_text(text, member_name, filing_date, pdf_url)
                    trades.extend(page_trades)

        except Exception as e:
            logger.error(f"Error parsing PDF {pdf_url}: {e}")

        return trades

    def _extract_trades_from_text(self, text: str, member_name: str, filing_date: str, pdf_url: str) -> List[Dict]:
        """Extract trade information from PDF text"""
        trades = []

        # Split into lines
        lines = text.split("\n")

        # Look for transaction patterns
        # House PDFs are inconsistent, so we use multiple patterns

        for i, line in enumerate(lines):
            # Skip header lines
            if any(keyword in line.lower() for keyword in ["periodic transaction report", "name", "filing status"]):
                continue

            # Look for transaction indicators
            if any(keyword in line.lower() for keyword in ["purchase", "sale", "sell", "buy", "exchange"]):
                try:
                    trade = self._parse_transaction_line(line, lines[i:i+5])  # Look ahead 5 lines
                    if trade:
                        trade["politician_name"] = member_name
                        trade["chamber"] = "house"
                        trade["source"] = "house_clerk"
                        trade["source_url"] = pdf_url
                        trade["disclosure_date"] = self._parse_date(filing_date)
                        trades.append(trade)
                except Exception as e:
                    logger.debug(f"Error parsing line: {e}")
                    continue

        return trades

    def _parse_transaction_line(self, line: str, context_lines: List[str]) -> Optional[Dict]:
        """Parse a single transaction from text line and context"""
        # Combine line with context for better parsing
        full_text = " ".join(context_lines)

        # Extract transaction type
        transaction_type = None
        if re.search(r'\bpurchase\b|\bbuy\b', full_text, re.IGNORECASE):
            transaction_type = "purchase"
        elif re.search(r'\bsale\b|\bsell\b', full_text, re.IGNORECASE):
            transaction_type = "sale"
        elif re.search(r'\bexchange\b', full_text, re.IGNORECASE):
            transaction_type = "exchange"

        if not transaction_type:
            return None

        # Extract ticker (1-5 uppercase letters)
        ticker_match = re.search(r'\b([A-Z]{1,5})\b', full_text)
        ticker = ticker_match.group(1) if ticker_match else ""

        # Extract date (MM/DD/YYYY format)
        date_match = re.search(r'(\d{1,2}/\d{1,2}/\d{4})', full_text)
        transaction_date = self._parse_date(date_match.group(1)) if date_match else None

        # Extract amount range
        amount_match = re.search(r'\$?([\d,]+)\s*-\s*\$?([\d,]+)', full_text)
        amount_min = None
        amount_max = None

        if amount_match:
            amount_min = float(amount_match.group(1).replace(",", ""))
            amount_max = float(amount_match.group(2).replace(",", ""))

        # Must have at least ticker and transaction type
        if not ticker or not transaction_type:
            return None

        return {
            "ticker": ticker,
            "asset_name": "",  # Hard to extract from inconsistent PDFs
            "transaction_type": transaction_type,
            "transaction_date": transaction_date,
            "amount_min": amount_min,
            "amount_max": amount_max,
            "owner": "Self",  # Default, hard to extract
            "asset_type": "Stock",  # Default
            "comment": "",
        }

    def _parse_date(self, date_str: str) -> Optional[str]:
        """Parse date string to YYYY-MM-DD format"""
        try:
            dt = datetime.strptime(date_str, "%m/%d/%Y")
            return dt.strftime("%Y-%m-%d")
        except:
            try:
                dt = datetime.strptime(date_str, "%Y-%m-%d")
                return dt.strftime("%Y-%m-%d")
            except:
                return None


# Example usage
if __name__ == "__main__":
    scraper = HouseScraper()
    trades = scraper.scrape_periodic_transactions(year=2024)
    print(f"Scraped {len(trades)} trades")
    if trades:
        print("Sample trade:", trades[0])
