"""
NewsAPI Collector Module

Fetches real-time news for AI companies using NewsAPI.
https://newsapi.org/
"""

import requests
from datetime import datetime, timedelta
from typing import Optional


class NewsAPICollector:
    """Collector for fetching news from NewsAPI."""

    BASE_URL = "https://newsapi.org/v2"

    # Company search terms for better results
    COMPANY_QUERIES = {
        "NVDA": "NVIDIA OR (Jensen Huang) OR (GeForce) OR (CUDA)",
        "MSFT": "Microsoft AND (AI OR Azure OR Copilot OR OpenAI)",
        "GOOGL": "Google AND (AI OR Gemini OR Bard OR DeepMind)",
        "META": "Meta AND (AI OR Llama OR Instagram OR Facebook AI)",
        "AMZN": "Amazon AND (AWS OR Bedrock OR Anthropic OR AI)",
        "AAPL": "Apple AND (AI OR Siri OR Machine Learning)",
    }

    def __init__(self, api_key: str):
        """
        Initialize the NewsAPI collector.

        Args:
            api_key: NewsAPI API key
        """
        self.api_key = api_key
        self.headers = {"X-Api-Key": api_key}

    def search_news(
        self,
        query: str,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None,
        language: str = "en",
        sort_by: str = "relevancy",
        page_size: int = 100
    ) -> list[dict]:
        """
        Search for news articles.

        Args:
            query: Search query
            from_date: Start date (YYYY-MM-DD)
            to_date: End date (YYYY-MM-DD)
            language: Language code
            sort_by: Sort order (relevancy, popularity, publishedAt)
            page_size: Number of results (max 100)

        Returns:
            List of article dictionaries
        """
        params = {
            "q": query,
            "language": language,
            "sortBy": sort_by,
            "pageSize": min(page_size, 100),
        }

        if from_date:
            params["from"] = from_date
        if to_date:
            params["to"] = to_date

        try:
            response = requests.get(
                f"{self.BASE_URL}/everything",
                headers=self.headers,
                params=params,
                timeout=30
            )
            response.raise_for_status()
            data = response.json()

            if data.get("status") == "ok":
                return data.get("articles", [])
            else:
                print(f"NewsAPI error: {data.get('message', 'Unknown error')}")
                return []

        except requests.exceptions.RequestException as e:
            print(f"NewsAPI request failed: {e}")
            return []

    def get_company_news(
        self,
        ticker: str,
        days_back: int = 7,
        page_size: int = 50
    ) -> list[dict]:
        """
        Get recent news for a specific company.

        Args:
            ticker: Stock ticker (NVDA, MSFT, etc.)
            days_back: Number of days to look back
            page_size: Number of results

        Returns:
            List of article dictionaries with added metadata
        """
        query = self.COMPANY_QUERIES.get(ticker, ticker)

        to_date = datetime.now()
        from_date = to_date - timedelta(days=days_back)

        articles = self.search_news(
            query=query,
            from_date=from_date.strftime("%Y-%m-%d"),
            to_date=to_date.strftime("%Y-%m-%d"),
            page_size=page_size
        )

        # Add ticker metadata to each article
        for article in articles:
            article["ticker"] = ticker
            article["fetched_at"] = datetime.now().isoformat()

        return articles

    def get_latest_headlines(
        self,
        category: str = "technology",
        country: str = "us",
        page_size: int = 20
    ) -> list[dict]:
        """
        Get latest top headlines.

        Args:
            category: News category (technology, business, etc.)
            country: Country code
            page_size: Number of results

        Returns:
            List of article dictionaries
        """
        params = {
            "category": category,
            "country": country,
            "pageSize": min(page_size, 100),
        }

        try:
            response = requests.get(
                f"{self.BASE_URL}/top-headlines",
                headers=self.headers,
                params=params,
                timeout=30
            )
            response.raise_for_status()
            data = response.json()

            if data.get("status") == "ok":
                return data.get("articles", [])
            return []

        except requests.exceptions.RequestException as e:
            print(f"NewsAPI request failed: {e}")
            return []

    def get_all_company_news(
        self,
        tickers: list[str],
        days_back: int = 7
    ) -> dict[str, list[dict]]:
        """
        Get news for multiple companies.

        Args:
            tickers: List of stock tickers
            days_back: Number of days to look back

        Returns:
            Dictionary mapping ticker to list of articles
        """
        all_news = {}
        for ticker in tickers:
            articles = self.get_company_news(ticker, days_back)
            all_news[ticker] = articles
            print(f"  {ticker}: {len(articles)} articles")
        return all_news


def format_article_for_display(article: dict) -> dict:
    """
    Format an article for display in the dashboard.

    Args:
        article: Raw article dictionary from NewsAPI

    Returns:
        Formatted article dictionary
    """
    published = article.get("publishedAt", "")
    if published:
        try:
            dt = datetime.fromisoformat(published.replace("Z", "+00:00"))
            published = dt.strftime("%Y-%m-%d %H:%M")
        except:
            pass

    return {
        "title": article.get("title", "No title"),
        "description": article.get("description", ""),
        "source": article.get("source", {}).get("name", "Unknown"),
        "published": published,
        "url": article.get("url", ""),
        "ticker": article.get("ticker", ""),
    }


if __name__ == "__main__":
    import os

    api_key = os.environ.get("NEWSAPI_KEY")
    if not api_key:
        print("Set NEWSAPI_KEY environment variable to test")
    else:
        collector = NewsAPICollector(api_key)

        print("Fetching NVDA news...")
        articles = collector.get_company_news("NVDA", days_back=7)
        print(f"Found {len(articles)} articles")

        for article in articles[:3]:
            formatted = format_article_for_display(article)
            print(f"\n{formatted['published']} - {formatted['source']}")
            print(f"  {formatted['title']}")
