from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "postgresql://user:password@localhost:5432/congress_tracker"

    # API Keys
    FINNHUB_API_KEY: str = ""
    FMP_API_KEY: str = ""
    POLYGON_API_KEY: str = ""

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Application
    DEBUG: bool = True
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    ALLOWED_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:8000"]

    # Scraping
    SCRAPER_RATE_LIMIT: int = 10
    SCRAPER_TIMEOUT: int = 30

    # Alerts
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    ALERT_EMAIL_FROM: str = "alerts@congresstracker.com"

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
