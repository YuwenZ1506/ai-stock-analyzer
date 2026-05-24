"""
Event Detector Module

Uses LLM to filter news and detect major market-moving events.
"""

import json
from datetime import datetime
from typing import Optional

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage


class EventDetector:
    """Detects major events from news articles using LLM."""

    SYSTEM_PROMPT = """You are a financial analyst specializing in AI/tech stocks.
Your job is to evaluate news articles and determine if they represent MAJOR market-moving events.

MAJOR events include:
- Product launches (new chips, AI models, major software releases)
- Earnings reports and guidance changes
- Major partnerships or acquisitions
- Executive changes (CEO, CTO)
- Regulatory news (antitrust, investigations)
- Technical breakthroughs with commercial impact
- Significant funding rounds

NOT major events:
- Routine updates or minor features
- Opinion pieces or speculation
- Stock price movement reports (that's the effect, not the cause)
- General industry news not specific to the company
- Rehashed old news

For each article, respond with JSON:
{
    "is_major_event": true/false,
    "event_type": "product_launch|earnings_report|partnership|acquisition|ceo_change|regulatory_news|technical_breakthrough|funding_round|other",
    "importance": 1-10,
    "summary": "One sentence summary of the event",
    "reasoning": "Why this is/isn't a major event"
}

Only return valid JSON, no other text."""

    def __init__(self, api_key: str, model: str = "claude-sonnet-4-20250514"):
        """
        Initialize the event detector.

        Args:
            api_key: Anthropic API key
            model: Model to use
        """
        self.llm = ChatAnthropic(
            api_key=api_key,
            model=model,
            temperature=0.1,
            max_tokens=500
        )

    def evaluate_article(self, article: dict) -> dict:
        """
        Evaluate if an article represents a major event.

        Args:
            article: Article dictionary from NewsAPI

        Returns:
            Evaluation result with is_major_event, event_type, importance, etc.
        """
        title = article.get("title", "")
        description = article.get("description", "")
        source = article.get("source", {}).get("name", "Unknown")
        ticker = article.get("ticker", "")
        published = article.get("publishedAt", "")

        prompt = f"""Evaluate this news article for {ticker}:

Source: {source}
Published: {published}
Title: {title}
Description: {description}

Is this a MAJOR market-moving event?"""

        try:
            response = self.llm.invoke([
                SystemMessage(content=self.SYSTEM_PROMPT),
                HumanMessage(content=prompt)
            ])

            # Parse JSON response
            content = response.content.strip()
            # Handle markdown code blocks
            if content.startswith("```"):
                content = content.split("```")[1]
                if content.startswith("json"):
                    content = content[4:]
                content = content.strip()

            result = json.loads(content)
            result["article"] = {
                "title": title,
                "description": description,
                "source": source,
                "url": article.get("url", ""),
                "published": published,
                "ticker": ticker
            }
            return result

        except json.JSONDecodeError as e:
            print(f"Failed to parse LLM response: {e}")
            return {
                "is_major_event": False,
                "event_type": "unknown",
                "importance": 0,
                "summary": "",
                "reasoning": f"Parse error: {e}",
                "article": article
            }
        except Exception as e:
            print(f"LLM evaluation failed: {e}")
            return {
                "is_major_event": False,
                "event_type": "unknown",
                "importance": 0,
                "summary": "",
                "reasoning": f"Error: {e}",
                "article": article
            }

    def filter_major_events(
        self,
        articles: list[dict],
        min_importance: int = 6
    ) -> list[dict]:
        """
        Filter articles to only major events.

        Args:
            articles: List of articles from NewsAPI
            min_importance: Minimum importance score (1-10)

        Returns:
            List of major event evaluations
        """
        major_events = []

        for i, article in enumerate(articles):
            print(f"  Evaluating article {i+1}/{len(articles)}...", end="\r")

            result = self.evaluate_article(article)

            if result.get("is_major_event") and result.get("importance", 0) >= min_importance:
                major_events.append(result)

        print(f"  Found {len(major_events)} major events from {len(articles)} articles")
        return major_events

    def detect_events_for_ticker(
        self,
        articles: list[dict],
        ticker: str,
        min_importance: int = 6
    ) -> list[dict]:
        """
        Detect major events for a specific ticker.

        Args:
            articles: List of articles
            ticker: Stock ticker
            min_importance: Minimum importance score

        Returns:
            List of detected events with full analysis
        """
        # Add ticker to articles if not present
        for article in articles:
            if "ticker" not in article:
                article["ticker"] = ticker

        return self.filter_major_events(articles, min_importance)


def convert_to_event_format(detection_result: dict) -> dict:
    """
    Convert detection result to the event format used by analyzer.

    Args:
        detection_result: Result from EventDetector

    Returns:
        Event dictionary compatible with analyzer.py
    """
    article = detection_result.get("article", {})
    published = article.get("published", "")

    # Parse date
    if published:
        try:
            dt = datetime.fromisoformat(published.replace("Z", "+00:00"))
            date_str = dt.strftime("%Y-%m-%d")
        except:
            date_str = datetime.now().strftime("%Y-%m-%d")
    else:
        date_str = datetime.now().strftime("%Y-%m-%d")

    # Map ticker to company name
    company_names = {
        "NVDA": "NVIDIA",
        "MSFT": "Microsoft",
        "GOOGL": "Google",
        "META": "Meta",
        "AMZN": "Amazon",
        "AAPL": "Apple"
    }

    ticker = article.get("ticker", "")

    return {
        "company": company_names.get(ticker, ticker),
        "ticker": ticker,
        "date": date_str,
        "event": detection_result.get("summary", article.get("title", "")),
        "event_type": detection_result.get("event_type", "other"),
        "importance": detection_result.get("importance", 5),
        "source": article.get("source", "NewsAPI"),
        "url": article.get("url", ""),
        "detected_at": datetime.now().isoformat()
    }


if __name__ == "__main__":
    import os

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("Set ANTHROPIC_API_KEY environment variable")
    else:
        # Test with sample article
        detector = EventDetector(api_key)

        test_article = {
            "title": "NVIDIA Announces Blackwell B200 GPU at GTC 2024",
            "description": "NVIDIA CEO Jensen Huang unveiled the Blackwell B200, the company's next-generation AI chip, claiming 30x performance improvement over the H100.",
            "source": {"name": "Reuters"},
            "publishedAt": "2024-03-18T10:00:00Z",
            "url": "https://example.com/nvidia-blackwell",
            "ticker": "NVDA"
        }

        print("Testing event detection...")
        result = detector.evaluate_article(test_article)
        print(f"\nResult: {json.dumps(result, indent=2)}")
