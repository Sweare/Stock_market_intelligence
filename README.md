# Congressional Stock Trading Tracker

A comprehensive full-stack application to track, analyze, and visualize Congressional stock trading disclosures. Identifies trading patterns, clusters, sector trends, and performance metrics across politicians.

## Features

### Core Functionality
- **Real-time Trade Tracking**: Monitor Congressional stock trades with 30-45 day disclosure lag
- **Multiple Data Sources**:
  - Senate EDGAR (efdsearch.senate.gov)
  - House Clerk disclosures (disclosures-clerk.house.gov)
  - Finnhub Congressional Trading API
  - Financial Modeling Prep API

### Advanced Analytics
- **Performance Tracking**: Calculate returns for each politician vs S&P 500 benchmark
- **Trade Clustering Detection**: Flag when multiple politicians buy/sell the same stock within days
- **Sector Analysis**: Aggregate trades by sector to identify emerging trends
- **Alert System**: Email/SMS notifications for significant trading activity
- **Portfolio Reconstruction**: Build historical portfolio snapshots

### User Interface
- **Interactive Dashboard**: Real-time statistics and visualizations
- **Politician Profiles**: Detailed trading history and performance metrics
- **Trade Browser**: Advanced filtering by date, ticker, chamber, and transaction type
- **Cluster Visualization**: See coordinated trading patterns
- **Sector Trends**: Visual representation of sector-wide trading activity

## Tech Stack

### Backend
- **FastAPI**: High-performance async API framework
- **PostgreSQL**: Robust relational database
- **SQLAlchemy**: ORM with Alembic migrations
- **Celery + Redis**: Task scheduling and caching
- **Selenium + BeautifulSoup**: Web scraping
- **PDFPlumber**: PDF parsing for House disclosures

### Frontend
- **Next.js 14**: React framework with App Router
- **TypeScript**: Type-safe development
- **Tailwind CSS**: Utility-first styling
- **Recharts**: Data visualization
- **Axios**: HTTP client

### Data Sources
- **Finnhub API**: Congressional trading data
- **Financial Modeling Prep**: Historical trading data (2012+)
- **Senate EDGAR**: Official Senate disclosures
- **House Clerk**: Official House disclosures

## Project Structure

```
Stock_market_intelligence/
├── backend/
│   ├── main.py                      # FastAPI application
│   ├── config.py                    # Configuration management
│   ├── database.py                  # Database setup
│   ├── models.py                    # SQLAlchemy models
│   ├── schemas.py                   # Pydantic schemas
│   ├── requirements.txt             # Python dependencies
│   ├── scrapers/
│   │   ├── senate_scraper.py        # Senate EDGAR scraper
│   │   └── house_scraper.py         # House Clerk scraper
│   ├── integrations/
│   │   ├── finnhub_client.py        # Finnhub API client
│   │   └── fmp_client.py            # FMP API client
│   ├── services/
│   │   ├── data_processor.py        # Data processing & enrichment
│   │   └── analytics.py             # Analytics service
│   └── alembic/                     # Database migrations
├── frontend/
│   ├── app/
│   │   ├── page.tsx                 # Dashboard page
│   │   ├── politicians/page.tsx     # Politicians page
│   │   └── trades/page.tsx          # Trades page
│   ├── components/
│   │   ├── DashboardHeader.tsx
│   │   ├── StatsCards.tsx
│   │   ├── TradeClustersList.tsx
│   │   ├── SectorTrendsList.tsx
│   │   ├── RecentAlerts.tsx
│   │   └── TrendingTickers.tsx
│   ├── lib/
│   │   └── api.ts                   # API client
│   ├── package.json
│   └── tsconfig.json
├── docker-compose.yml               # Docker orchestration
└── README.md                        # This file
```

## Quick Start

### Prerequisites
- Docker & Docker Compose
- Python 3.11+ (for local development)
- Node.js 18+ (for local development)
- PostgreSQL 15+ (for local development)

### Using Docker (Recommended)

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd Stock_market_intelligence
   ```

2. **Set up environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your API keys
   ```

3. **Start the application**
   ```bash
   docker-compose up -d
   ```

4. **Access the application**
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Documentation: http://localhost:8000/docs

### Local Development

#### Backend Setup

1. **Create virtual environment**
   ```bash
   cd backend
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up database**
   ```bash
   # Create PostgreSQL database
   createdb congress_tracker

   # Run migrations
   alembic upgrade head
   ```

4. **Configure environment**
   ```bash
   cp .env.example .env
   # Edit .env with your settings
   ```

5. **Start the server**
   ```bash
   uvicorn main:app --reload
   ```

#### Frontend Setup

1. **Install dependencies**
   ```bash
   cd frontend
   npm install
   ```

2. **Configure environment**
   ```bash
   cp .env.example .env
   # Edit .env with backend URL
   ```

3. **Start development server**
   ```bash
   npm run dev
   ```

## API Configuration

### Finnhub API
- Sign up: https://finnhub.io/register
- Plans start at $0/month (60 API calls/minute)
- Endpoint: Congressional Trading

### Financial Modeling Prep
- Sign up: https://site.financialmodelingprep.com/developer/docs
- Plans start at $14/month
- Endpoints: Senate Trading, House Trading

### Optional: Polygon.io
- For stock price data
- Plans start at $29/month

## Usage Guide

### Import Data

Import trades from various sources:

```bash
# Import from Finnhub
curl -X POST http://localhost:8000/api/import/finnhub

# Import from FMP
curl -X POST http://localhost:8000/api/import/fmp

# Import from Senate EDGAR (requires Selenium)
curl -X POST http://localhost:8000/api/import/senate_edgar

# Import from House Clerk
curl -X POST http://localhost:8000/api/import/house_clerk
```

### Analyze Data

```bash
# Detect trade clusters
curl -X POST "http://localhost:8000/api/clusters/detect?lookback_days=7&min_politicians=3"

# Analyze sector trends
curl -X POST "http://localhost:8000/api/sectors/analyze?period_days=30"

# Calculate politician performance
curl -X POST "http://localhost:8000/api/performance/calculate/1?days=90"
```

### Query API

```bash
# Get recent trades
curl "http://localhost:8000/api/trades?page_size=20"

# Get trades by ticker
curl "http://localhost:8000/api/trades?ticker=AAPL"

# Get politicians
curl "http://localhost:8000/api/politicians?chamber=senate"

# Get dashboard stats
curl "http://localhost:8000/api/dashboard"
```

## Database Schema

### Key Tables
- **politicians**: Politician information and metadata
- **trades**: Stock trading transactions
- **stock_prices**: Historical stock prices
- **performance_metrics**: Calculated performance data
- **trade_clusters**: Detected trading clusters
- **sector_trends**: Sector-wide trading trends
- **alerts**: System alerts and notifications

## Features in Detail

### Performance Tracking
- Calculates portfolio returns for each politician
- Compares against S&P 500 benchmark
- Calculates alpha (excess return)
- Win/loss rate tracking

### Trade Clustering
- Detects when 3+ politicians trade the same stock within 7 days
- Assigns cluster scores based on:
  - Number of politicians involved
  - Time span of trades
  - Transaction volume
- Generates alerts for significant clusters

### Sector Analysis
- Groups trades by sector
- Calculates net flow (purchases - sales)
- Identifies bullish/bearish trends
- Tracks unique politicians per sector

### Alert System
- **Trade Cluster Alerts**: Multiple politicians trading same stock
- **Sector Trend Alerts**: Strong directional trends in sectors
- **Politician Activity Alerts**: Unusual trading volume

## Legal & Compliance

### Data Sources
All Congressional trading data is **public information** under the STOCK Act of 2012. This application aggregates publicly available disclosures from:
- Senate EDGAR database
- House Clerk Financial Disclosure portal
- Licensed API providers (Finnhub, FMP)

### Disclaimer
- Data has 30-45 day reporting lag per STOCK Act requirements
- Information is for educational and informational purposes only
- Not financial advice or investment recommendations
- Always verify data with official sources

### Rate Limits
- Respect rate limits: max 10 requests/second for SEC endpoints
- Use API keys responsibly
- Cache data to minimize redundant requests

## Deployment

### AWS ECS/Fargate

1. **Build and push Docker images**
   ```bash
   docker build -t congress-tracker-backend ./backend
   docker build -t congress-tracker-frontend ./frontend

   docker tag congress-tracker-backend:latest <aws-account>.dkr.ecr.<region>.amazonaws.com/congress-tracker-backend:latest
   docker push <aws-account>.dkr.ecr.<region>.amazonaws.com/congress-tracker-backend:latest
   ```

2. **Create ECS task definitions and services**
3. **Set up RDS PostgreSQL instance**
4. **Configure environment variables**
5. **Set up Application Load Balancer**

### Railway (Simplified Deployment)

1. **Connect GitHub repository**
2. **Configure environment variables**
3. **Deploy with one click**

## Cost Estimate

### Monthly Operating Costs
- **API Subscriptions**: $14-50/month
  - Finnhub: $0-10/month
  - FMP: $14-29/month
  - Polygon (optional): $29/month

- **Hosting** (AWS):
  - ECS Fargate: $15-30/month
  - RDS PostgreSQL: $15-50/month
  - Total: $30-80/month

- **Alternative** (Railway): $10-30/month all-in

## Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## Future Enhancements

- [ ] Mobile app (React Native)
- [ ] Real-time WebSocket updates
- [ ] Advanced portfolio analysis tools
- [ ] Machine learning prediction models
- [ ] Email/SMS alert subscriptions
- [ ] Export to CSV/Excel
- [ ] Public API with rate limiting
- [ ] Social sharing features
- [ ] Comparison with fund managers

## License

MIT License - see LICENSE file for details

## Support

For issues, questions, or feature requests:
- Open an issue on GitHub
- Email: support@congresstracker.com

## Acknowledgments

- Data sources: Senate EDGAR, House Clerk, Finnhub, FMP
- Inspiration: Unusual Whales, Quiver Quantitative, Capitol Trades

## Disclaimer

This application provides access to publicly available Congressional trading data. It is not affiliated with or endorsed by the United States Congress, Senate, or House of Representatives. All data should be independently verified. Not financial advice.
