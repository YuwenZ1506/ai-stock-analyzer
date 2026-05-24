"""
LLM Analyzer Module

Uses LangChain + Anthropic Claude to:
1. Classify news events
2. Analyze stock price patterns around events
3. Generate insights and summaries
"""

import json
import os
from typing import Optional
from langchain_anthropic import ChatAnthropic
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser


def get_llm(api_key: str, model: str = "claude-sonnet-4-20250514", temperature: float = 0.1):
    """
    Initialize the LLM client.

    Args:
        api_key: Anthropic API key
        model: Model name to use
        temperature: Sampling temperature

    Returns:
        ChatAnthropic instance
    """
    return ChatAnthropic(
        api_key=api_key,
        model=model,
        temperature=temperature,
        max_tokens=2000
    )


def classify_event(
    llm: ChatAnthropic,
    event_description: str,
    company: str,
    valid_event_types: list[str]
) -> dict:
    """
    Classify a news event using LLM.

    Args:
        llm: The LLM instance
        event_description: Description of the event
        company: Company name
        valid_event_types: List of valid event type categories

    Returns:
        Dictionary with classification:
        {
            "event_type": str,
            "importance": int (1-10),
            "summary": str,
            "expected_impact": str ("positive", "negative", "neutral")
        }
    """
    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are a financial analyst specializing in AI/tech companies.
Classify the given event and assess its potential market impact.

You must respond with valid JSON only, no other text."""),
        ("user", """Classify this event for {company}:

Event: {event_description}

Valid event types: {event_types}

Respond with JSON:
{{
    "event_type": "one of the valid types",
    "importance": 1-10 score,
    "summary": "brief one-line summary",
    "expected_impact": "positive/negative/neutral"
}}""")
    ])

    chain = prompt | llm

    response = chain.invoke({
        "company": company,
        "event_description": event_description,
        "event_types": ", ".join(valid_event_types)
    })

    # Parse JSON from response
    try:
        # Extract JSON from response content
        content = response.content
        # Find JSON in response
        start = content.find("{")
        end = content.rfind("}") + 1
        if start >= 0 and end > start:
            return json.loads(content[start:end])
    except json.JSONDecodeError:
        pass

    return {
        "event_type": "unknown",
        "importance": 5,
        "summary": event_description[:100],
        "expected_impact": "neutral"
    }


def analyze_price_reaction(
    llm: ChatAnthropic,
    event_description: str,
    company: str,
    ticker: str,
    returns_before: list[float],
    returns_after: list[float],
    price_change_5d: Optional[float],
    price_change_20d: Optional[float]
) -> dict:
    """
    Analyze stock price reaction to an event using LLM.

    Args:
        llm: The LLM instance
        event_description: Description of the event
        company: Company name
        ticker: Stock ticker
        returns_before: Daily returns T-5 to T-1
        returns_after: Daily returns T+1 to T+20
        price_change_5d: Cumulative change T to T+5
        price_change_20d: Cumulative change T to T+20

    Returns:
        Dictionary with analysis
    """
    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are a quantitative analyst studying how markets react to AI company news.
Analyze the stock price movement around the given event.
Be concise and focus on actionable insights.

Respond with valid JSON only."""),
        ("user", """Analyze market reaction for {company} ({ticker}):

Event: {event_description}

Price Data:
- Returns 5 days BEFORE event: {returns_before}
- Returns 20 days AFTER event: {returns_after}
- 5-day cumulative change: {change_5d}%
- 20-day cumulative change: {change_20d}%

Analyze and respond with JSON:
{{
    "reaction_timing": "pre-event/immediate/delayed/none",
    "reaction_strength": "strong/moderate/weak/none",
    "reaction_direction": "positive/negative/mixed",
    "sustained": true/false,
    "key_observation": "one sentence insight",
    "trading_pattern": "description of the pattern"
}}""")
    ])

    chain = prompt | llm

    # Format the data
    returns_before_str = [f"{r:.2f}%" for r in returns_before] if returns_before else ["N/A"]
    returns_after_str = [f"{r:.2f}%" for r in returns_after[:10]] if returns_after else ["N/A"]

    response = chain.invoke({
        "company": company,
        "ticker": ticker,
        "event_description": event_description,
        "returns_before": ", ".join(returns_before_str),
        "returns_after": ", ".join(returns_after_str),
        "change_5d": f"{price_change_5d:.2f}" if price_change_5d else "N/A",
        "change_20d": f"{price_change_20d:.2f}" if price_change_20d else "N/A"
    })

    try:
        content = response.content
        start = content.find("{")
        end = content.rfind("}") + 1
        if start >= 0 and end > start:
            return json.loads(content[start:end])
    except json.JSONDecodeError:
        pass

    return {
        "reaction_timing": "unknown",
        "reaction_strength": "unknown",
        "reaction_direction": "unknown",
        "sustained": False,
        "key_observation": "Analysis failed",
        "trading_pattern": "Unknown"
    }


def generate_summary_report(
    llm: ChatAnthropic,
    all_analyses: list[dict],
    company: Optional[str] = None
) -> str:
    """
    Generate a summary report of all analyzed events.

    Args:
        llm: The LLM instance
        all_analyses: List of analysis results
        company: Optional company filter

    Returns:
        Markdown formatted summary report
    """
    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are a senior financial analyst writing a research report.
Summarize the market reaction patterns across multiple events.
Be professional, concise, and highlight actionable insights."""),
        ("user", """Write a summary report for these analyzed events:

{analyses_json}

Include:
1. Overall patterns observed
2. Which event types cause strongest reactions
3. Typical reaction timing (pre-event anticipation vs post-event)
4. Key differences between companies (if multiple)
5. Investment implications

Write in clear markdown format.""")
    ])

    chain = prompt | llm

    # Filter by company if specified
    analyses = all_analyses
    if company:
        analyses = [a for a in analyses if a.get("company") == company]

    response = chain.invoke({
        "analyses_json": json.dumps(analyses, indent=2)
    })

    return response.content


def discover_events_with_llm(
    llm: ChatAnthropic,
    company: str,
    ticker: str,
    year: int
) -> list[dict]:
    """
    Use LLM to discover major events for a company in a given year.

    Note: This relies on the LLM's training data and may not have
    the most recent events.

    Args:
        llm: The LLM instance
        company: Company name
        ticker: Stock ticker
        year: Year to search

    Returns:
        List of discovered events
    """
    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are a financial research assistant.
List major news events that would significantly impact stock price.
Focus on product launches, earnings surprises, major partnerships, and leadership changes.
Only include events you are confident about with specific dates.

Respond with valid JSON only."""),
        ("user", """List the major events for {company} ({ticker}) in {year} that likely impacted stock price.

Respond with JSON array:
[
    {{
        "date": "YYYY-MM-DD",
        "event": "description",
        "event_type": "product_launch/earnings_report/partnership/acquisition/ceo_change/regulatory_news",
        "importance": 1-10
    }}
]

Only include events you are certain about. If unsure about dates, skip the event.""")
    ])

    chain = prompt | llm

    response = chain.invoke({
        "company": company,
        "ticker": ticker,
        "year": year
    })

    try:
        content = response.content
        start = content.find("[")
        end = content.rfind("]") + 1
        if start >= 0 and end > start:
            events = json.loads(content[start:end])
            # Add company and ticker to each event
            for event in events:
                event["company"] = company
                event["ticker"] = ticker
            return events
    except json.JSONDecodeError:
        pass

    return []


if __name__ == "__main__":
    # Test requires API key
    print("LLM Analyzer Module")
    print("=" * 60)
    print("\nTo test, set ANTHROPIC_API_KEY environment variable")
    print("and run the main analyzer script.")
