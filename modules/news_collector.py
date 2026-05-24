"""
News Collector Module

Collects major news events for AI companies using:
1. Manual event database (known major events)
2. LLM-powered web search for discovering events
"""

import json
from datetime import datetime
from typing import Optional

# Pre-defined major events for AI companies (2023-2024)
# This serves as a baseline dataset
KNOWN_EVENTS = [
    # NVIDIA Events
    {
        "company": "NVIDIA",
        "ticker": "NVDA",
        "date": "2024-03-18",
        "event": "GTC 2024 Keynote - Blackwell GPU Architecture Announced",
        "event_type": "product_launch",
        "importance": 10
    },
    {
        "company": "NVIDIA",
        "ticker": "NVDA",
        "date": "2024-02-21",
        "event": "Q4 FY2024 Earnings - Record Revenue $22.1B",
        "event_type": "earnings_report",
        "importance": 9
    },
    {
        "company": "NVIDIA",
        "ticker": "NVDA",
        "date": "2024-05-22",
        "event": "Q1 FY2025 Earnings - Revenue $26B, 10-for-1 Stock Split",
        "event_type": "earnings_report",
        "importance": 10
    },
    {
        "company": "NVIDIA",
        "ticker": "NVDA",
        "date": "2023-05-24",
        "event": "Q1 FY2024 Earnings - AI Demand Surge Guidance",
        "event_type": "earnings_report",
        "importance": 10
    },
    {
        "company": "NVIDIA",
        "ticker": "NVDA",
        "date": "2023-08-23",
        "event": "Q2 FY2024 Earnings - Data Center Revenue Doubles",
        "event_type": "earnings_report",
        "importance": 9
    },

    # Microsoft Events
    {
        "company": "Microsoft",
        "ticker": "MSFT",
        "date": "2023-01-23",
        "event": "Microsoft Announces $10B Investment in OpenAI",
        "event_type": "partnership",
        "importance": 10
    },
    {
        "company": "Microsoft",
        "ticker": "MSFT",
        "date": "2023-02-07",
        "event": "Bing AI with ChatGPT Integration Launch",
        "event_type": "product_launch",
        "importance": 9
    },
    {
        "company": "Microsoft",
        "ticker": "MSFT",
        "date": "2023-03-16",
        "event": "Microsoft 365 Copilot Announced",
        "event_type": "product_launch",
        "importance": 9
    },
    {
        "company": "Microsoft",
        "ticker": "MSFT",
        "date": "2024-01-30",
        "event": "Q2 FY2024 Earnings - Azure AI Revenue Growth",
        "event_type": "earnings_report",
        "importance": 8
    },

    # Google Events
    {
        "company": "Google",
        "ticker": "GOOGL",
        "date": "2023-02-06",
        "event": "Bard AI Chatbot Announcement",
        "event_type": "product_launch",
        "importance": 9
    },
    {
        "company": "Google",
        "ticker": "GOOGL",
        "date": "2023-12-06",
        "event": "Gemini AI Model Launch",
        "event_type": "product_launch",
        "importance": 10
    },
    {
        "company": "Google",
        "ticker": "GOOGL",
        "date": "2024-02-15",
        "event": "Gemini 1.5 Pro Announced - 1M Token Context",
        "event_type": "technical_breakthrough",
        "importance": 9
    },
    {
        "company": "Google",
        "ticker": "GOOGL",
        "date": "2024-05-14",
        "event": "Google I/O 2024 - Gemini Updates, AI Overview",
        "event_type": "product_launch",
        "importance": 9
    },

    # Meta Events
    {
        "company": "Meta",
        "ticker": "META",
        "date": "2023-02-24",
        "event": "LLaMA Model Open Source Release",
        "event_type": "product_launch",
        "importance": 9
    },
    {
        "company": "Meta",
        "ticker": "META",
        "date": "2023-07-18",
        "event": "Llama 2 Open Source Release",
        "event_type": "product_launch",
        "importance": 9
    },
    {
        "company": "Meta",
        "ticker": "META",
        "date": "2024-04-18",
        "event": "Llama 3 Release - 8B and 70B Models",
        "event_type": "product_launch",
        "importance": 9
    },
    {
        "company": "Meta",
        "ticker": "META",
        "date": "2023-09-27",
        "event": "Meta Connect - Quest 3, AI Studio Announced",
        "event_type": "product_launch",
        "importance": 8
    },

    # Amazon Events
    {
        "company": "Amazon",
        "ticker": "AMZN",
        "date": "2023-09-25",
        "event": "Amazon Invests $4B in Anthropic",
        "event_type": "partnership",
        "importance": 9
    },
    {
        "company": "Amazon",
        "ticker": "AMZN",
        "date": "2023-11-28",
        "event": "AWS re:Invent - Amazon Q AI Assistant Launch",
        "event_type": "product_launch",
        "importance": 8
    },
    {
        "company": "Amazon",
        "ticker": "AMZN",
        "date": "2024-03-27",
        "event": "Amazon Invests Additional $2.75B in Anthropic",
        "event_type": "partnership",
        "importance": 8
    },
]


def get_known_events(
    ticker: Optional[str] = None,
    event_type: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None
) -> list[dict]:
    """
    Get events from the known events database with optional filters.

    Args:
        ticker: Filter by stock ticker
        event_type: Filter by event type
        start_date: Filter events on or after this date
        end_date: Filter events on or before this date

    Returns:
        List of event dictionaries
    """
    events = KNOWN_EVENTS.copy()

    if ticker:
        events = [e for e in events if e["ticker"] == ticker]

    if event_type:
        events = [e for e in events if e["event_type"] == event_type]

    if start_date:
        events = [e for e in events if e["date"] >= start_date]

    if end_date:
        events = [e for e in events if e["date"] <= end_date]

    # Sort by date
    events.sort(key=lambda x: x["date"])

    return events


def get_events_by_company(company_name: str) -> list[dict]:
    """Get all events for a specific company."""
    return [e for e in KNOWN_EVENTS if e["company"].lower() == company_name.lower()]


def get_events_by_ticker(ticker: str) -> list[dict]:
    """Get all events for a specific ticker."""
    return get_known_events(ticker=ticker)


def add_custom_event(
    company: str,
    ticker: str,
    date: str,
    event: str,
    event_type: str,
    importance: int = 5
) -> dict:
    """
    Add a custom event to analyze.

    Args:
        company: Company name
        ticker: Stock ticker
        date: Event date (YYYY-MM-DD)
        event: Event description
        event_type: Type of event
        importance: Importance score (1-10)

    Returns:
        The created event dictionary
    """
    new_event = {
        "company": company,
        "ticker": ticker,
        "date": date,
        "event": event,
        "event_type": event_type,
        "importance": importance
    }
    return new_event


def save_events_to_file(events: list[dict], filepath: str) -> None:
    """Save events list to a JSON file."""
    with open(filepath, "w") as f:
        json.dump(events, f, indent=2)


def load_events_from_file(filepath: str) -> list[dict]:
    """Load events from a JSON file."""
    with open(filepath, "r") as f:
        return json.load(f)


if __name__ == "__main__":
    # Test the module
    print("Known Events Database")
    print("=" * 60)

    print(f"\nTotal events: {len(KNOWN_EVENTS)}")

    print("\nNVIDIA Events:")
    for event in get_events_by_ticker("NVDA"):
        print(f"  {event['date']}: {event['event'][:50]}...")

    print("\nProduct Launches (all companies):")
    for event in get_known_events(event_type="product_launch"):
        print(f"  {event['date']} [{event['ticker']}]: {event['event'][:40]}...")
