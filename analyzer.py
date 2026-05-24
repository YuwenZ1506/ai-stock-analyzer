#!/usr/bin/env python3
"""
AI Stock Analyzer - Main Script

Analyzes the relationship between major AI company news and stock price movements.

Usage:
    python analyzer.py                    # Run full analysis
    python analyzer.py --ticker NVDA      # Analyze single company
    python analyzer.py --quick            # Quick analysis (skip LLM)
"""

import json
import os
import sys
import argparse
from datetime import datetime
from pathlib import Path
from typing import Optional

# Add modules to path
sys.path.insert(0, str(Path(__file__).parent))

from modules.stock_fetcher import get_event_window_data
from modules.news_collector import get_known_events, get_events_by_ticker
from modules.llm_analyzer import get_llm, analyze_price_reaction, generate_summary_report
from modules.visualizer import (
    create_heatmap,
    create_comparison_chart,
    plot_event_returns,
    create_timeline_chart
)

import pandas as pd


def load_config() -> dict:
    """Load configuration from config.json."""
    config_path = Path(__file__).parent / "config.json"
    with open(config_path) as f:
        return json.load(f)


def analyze_single_event(
    event: dict,
    llm=None,
    days_before: int = 5,
    days_after: int = 20
) -> dict:
    """
    Analyze a single event's impact on stock price.

    Args:
        event: Event dictionary with company, ticker, date, event, event_type
        llm: Optional LLM instance for pattern analysis
        days_before: Days before event to analyze
        days_after: Days after event to analyze

    Returns:
        Analysis result dictionary
    """
    ticker = event["ticker"]
    date = event["date"]
    event_desc = event["event"]

    print(f"\n  Analyzing: {event_desc[:50]}...")

    # Get stock data around event
    stock_data = get_event_window_data(
        ticker=ticker,
        event_date=date,
        days_before=days_before,
        days_after=days_after
    )

    if not stock_data:
        print(f"    Warning: No stock data available for {date}")
        return None

    # Build analysis result
    result = {
        **event,
        "event_price": stock_data["event_price"],
        "price_change_5d": stock_data["price_change_5d"],
        "price_change_10d": stock_data["price_change_10d"],
        "price_change_20d": stock_data["price_change_20d"],
        "returns_before": stock_data["returns_before"],
        "returns_after": stock_data["returns_after"],
    }

    # Add LLM analysis if available
    if llm:
        try:
            llm_analysis = analyze_price_reaction(
                llm=llm,
                event_description=event_desc,
                company=event["company"],
                ticker=ticker,
                returns_before=stock_data["returns_before"],
                returns_after=stock_data["returns_after"],
                price_change_5d=stock_data["price_change_5d"],
                price_change_20d=stock_data["price_change_20d"]
            )
            result["llm_analysis"] = llm_analysis
        except Exception as e:
            print(f"    LLM analysis failed: {e}")

    # Print summary
    change_5d = stock_data["price_change_5d"]
    if change_5d is not None:
        direction = "+" if change_5d >= 0 else ""
        print(f"    5-day change: {direction}{change_5d:.2f}%")

    return result


def run_analysis(
    ticker: Optional[str] = None,
    use_llm: bool = True,
    save_results: bool = True
) -> list[dict]:
    """
    Run the full analysis pipeline.

    Args:
        ticker: Optional ticker to filter (analyze all if None)
        use_llm: Whether to use LLM for pattern analysis
        save_results: Whether to save results to files

    Returns:
        List of analysis results
    """
    config = load_config()

    print("=" * 60)
    print("AI Stock Analyzer")
    print("=" * 60)

    # Initialize LLM if enabled
    llm = None
    if use_llm:
        api_key = config["api_keys"].get("anthropic_api_key") or os.environ.get("ANTHROPIC_API_KEY")
        if api_key:
            print("\nInitializing LLM...")
            llm_settings = config.get("llm_settings", {})
            llm = get_llm(
                api_key=api_key,
                model=llm_settings.get("model", "claude-sonnet-4-20250514"),
                temperature=llm_settings.get("temperature", 0.1)
            )
            print("  LLM ready")
        else:
            print("\nWarning: No Anthropic API key found. Running without LLM analysis.")
            print("  Set ANTHROPIC_API_KEY env variable or add to config.json")

    # Get events to analyze
    if ticker:
        events = get_events_by_ticker(ticker)
        print(f"\nAnalyzing {len(events)} events for {ticker}")
    else:
        events = get_known_events()
        print(f"\nAnalyzing {len(events)} events across all companies")

    # Analysis window settings
    window = config.get("analysis_window", {})
    days_before = window.get("days_before", 5)
    days_after = window.get("days_after", 20)

    # Run analysis for each event
    results = []
    for event in events:
        result = analyze_single_event(
            event=event,
            llm=llm,
            days_before=days_before,
            days_after=days_after
        )
        if result:
            results.append(result)

    print(f"\n{'=' * 60}")
    print(f"Analysis complete: {len(results)} events analyzed")

    # Save results
    if save_results and results:
        output_dir = Path(__file__).parent / "output"
        output_dir.mkdir(exist_ok=True)

        # Save raw results as JSON
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        results_file = output_dir / f"analysis_{timestamp}.json"
        with open(results_file, "w") as f:
            json.dump(results, f, indent=2, default=str)
        print(f"\nResults saved to: {results_file}")

        # Generate visualizations
        print("\nGenerating visualizations...")

        # Create comparison chart
        create_comparison_chart(
            results,
            metric="price_change_5d",
            output_path=str(output_dir / f"comparison_{timestamp}.png")
        )

        # Create timeline
        create_timeline_chart(
            results,
            output_path=str(output_dir / f"timeline_{timestamp}.png")
        )

        # Create heatmap if we have enough data
        if len(results) >= 3:
            df = pd.DataFrame([{
                "company": r["ticker"],
                "event_type": r["event_type"],
                "return_5d": r["price_change_5d"] or 0
            } for r in results])

            create_heatmap(
                df,
                title="Average 5-Day Return by Event Type and Company",
                output_path=str(output_dir / f"heatmap_{timestamp}.png")
            )

        # Generate LLM summary report if available
        if llm and results:
            print("\nGenerating summary report...")
            try:
                report = generate_summary_report(llm, results)
                report_file = output_dir / f"report_{timestamp}.md"
                with open(report_file, "w") as f:
                    f.write(report)
                print(f"Report saved to: {report_file}")
            except Exception as e:
                print(f"Report generation failed: {e}")

    return results


def print_quick_summary(results: list[dict]) -> None:
    """Print a quick text summary of results."""
    print("\n" + "=" * 60)
    print("QUICK SUMMARY")
    print("=" * 60)

    # Group by company
    by_company = {}
    for r in results:
        ticker = r["ticker"]
        if ticker not in by_company:
            by_company[ticker] = []
        by_company[ticker].append(r)

    for ticker, events in by_company.items():
        print(f"\n{ticker}:")
        for event in sorted(events, key=lambda x: x["date"]):
            change = event.get("price_change_5d")
            if change is not None:
                direction = "+" if change >= 0 else ""
                print(f"  {event['date']}: {direction}{change:.1f}% - {event['event'][:40]}...")

    # Overall stats
    changes = [r["price_change_5d"] for r in results if r.get("price_change_5d") is not None]
    if changes:
        print(f"\nOverall Statistics:")
        print(f"  Average 5-day change: {sum(changes)/len(changes):.2f}%")
        print(f"  Best reaction: {max(changes):.2f}%")
        print(f"  Worst reaction: {min(changes):.2f}%")
        print(f"  Positive reactions: {len([c for c in changes if c > 0])}/{len(changes)}")


def main():
    parser = argparse.ArgumentParser(description="AI Stock Analyzer")
    parser.add_argument("--ticker", type=str, help="Analyze specific ticker only")
    parser.add_argument("--quick", action="store_true", help="Quick analysis without LLM")
    parser.add_argument("--no-save", action="store_true", help="Don't save results to files")

    args = parser.parse_args()

    results = run_analysis(
        ticker=args.ticker,
        use_llm=not args.quick,
        save_results=not args.no_save
    )

    print_quick_summary(results)


if __name__ == "__main__":
    main()
