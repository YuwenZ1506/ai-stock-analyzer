"""
Visualization Module

Creates charts and heatmaps for stock analysis results.
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from typing import Optional


def setup_style():
    """Set up matplotlib style for professional charts."""
    plt.style.use('seaborn-v0_8-whitegrid')
    plt.rcParams['figure.figsize'] = (12, 8)
    plt.rcParams['font.size'] = 10
    plt.rcParams['axes.titlesize'] = 14
    plt.rcParams['axes.labelsize'] = 12


def plot_event_returns(
    returns_before: list[float],
    returns_after: list[float],
    event_name: str,
    ticker: str,
    output_path: Optional[str] = None
) -> None:
    """
    Plot daily returns around an event.

    Args:
        returns_before: Returns before event
        returns_after: Returns after event
        event_name: Name of the event
        ticker: Stock ticker
        output_path: Path to save the chart
    """
    setup_style()

    # Create day labels
    days_before = list(range(-len(returns_before), 0))
    days_after = list(range(1, len(returns_after) + 1))

    all_days = days_before + [0] + days_after
    all_returns = returns_before + [0] + returns_after  # 0 for event day

    # Create figure
    fig, ax = plt.subplots(figsize=(12, 6))

    # Color bars based on positive/negative
    colors = ['green' if r >= 0 else 'red' for r in all_returns]

    ax.bar(all_days, all_returns, color=colors, alpha=0.7, edgecolor='black', linewidth=0.5)

    # Add event day marker
    ax.axvline(x=0, color='blue', linestyle='--', linewidth=2, label='Event Day')

    # Labels and title
    ax.set_xlabel('Days Relative to Event')
    ax.set_ylabel('Daily Return (%)')
    ax.set_title(f'{ticker}: Returns Around "{event_name[:50]}..."')
    ax.legend()

    # Add horizontal line at 0
    ax.axhline(y=0, color='black', linestyle='-', linewidth=0.5)

    plt.tight_layout()

    if output_path:
        plt.savefig(output_path, dpi=150, bbox_inches='tight')
        print(f"Chart saved to {output_path}")
    else:
        plt.show()

    plt.close()


def plot_cumulative_returns(
    returns_after: list[float],
    event_name: str,
    ticker: str,
    output_path: Optional[str] = None
) -> None:
    """
    Plot cumulative returns after an event.

    Args:
        returns_after: Daily returns after event
        event_name: Name of the event
        ticker: Stock ticker
        output_path: Path to save the chart
    """
    setup_style()

    # Calculate cumulative returns
    cumulative = np.cumsum(returns_after)
    days = list(range(1, len(returns_after) + 1))

    fig, ax = plt.subplots(figsize=(10, 6))

    # Plot line
    ax.plot(days, cumulative, 'b-', linewidth=2, marker='o', markersize=4)

    # Fill area
    ax.fill_between(days, cumulative, 0, alpha=0.3,
                    where=[c >= 0 for c in cumulative], color='green')
    ax.fill_between(days, cumulative, 0, alpha=0.3,
                    where=[c < 0 for c in cumulative], color='red')

    ax.axhline(y=0, color='black', linestyle='-', linewidth=0.5)

    ax.set_xlabel('Days After Event')
    ax.set_ylabel('Cumulative Return (%)')
    ax.set_title(f'{ticker}: Cumulative Returns After "{event_name[:40]}..."')

    plt.tight_layout()

    if output_path:
        plt.savefig(output_path, dpi=150, bbox_inches='tight')
    else:
        plt.show()

    plt.close()


def create_heatmap(
    data: pd.DataFrame,
    title: str = "Event Type vs Company: Average 5-Day Return",
    output_path: Optional[str] = None
) -> None:
    """
    Create a heatmap of returns by event type and company.

    Args:
        data: DataFrame with columns [company, event_type, return_5d]
        title: Chart title
        output_path: Path to save the chart
    """
    setup_style()

    # Pivot data for heatmap
    pivot_table = data.pivot_table(
        values='return_5d',
        index='event_type',
        columns='company',
        aggfunc='mean'
    )

    fig, ax = plt.subplots(figsize=(12, 8))

    # Create heatmap
    sns.heatmap(
        pivot_table,
        annot=True,
        fmt='.1f',
        cmap='RdYlGn',
        center=0,
        linewidths=0.5,
        ax=ax,
        cbar_kws={'label': 'Average Return (%)'}
    )

    ax.set_title(title)
    ax.set_xlabel('Company')
    ax.set_ylabel('Event Type')

    plt.tight_layout()

    if output_path:
        plt.savefig(output_path, dpi=150, bbox_inches='tight')
        print(f"Heatmap saved to {output_path}")
    else:
        plt.show()

    plt.close()


def create_comparison_chart(
    analyses: list[dict],
    metric: str = "price_change_5d",
    output_path: Optional[str] = None
) -> None:
    """
    Create a comparison bar chart across events.

    Args:
        analyses: List of analysis dictionaries
        metric: Which metric to plot
        output_path: Path to save the chart
    """
    setup_style()

    # Extract data
    labels = []
    values = []
    colors = []

    for analysis in analyses:
        event = analysis.get("event", "Unknown")[:30]
        ticker = analysis.get("ticker", "")
        value = analysis.get(metric, 0) or 0

        labels.append(f"{ticker}\n{event}...")
        values.append(value)
        colors.append('green' if value >= 0 else 'red')

    fig, ax = plt.subplots(figsize=(14, 8))

    bars = ax.barh(range(len(labels)), values, color=colors, alpha=0.7, edgecolor='black')

    ax.set_yticks(range(len(labels)))
    ax.set_yticklabels(labels, fontsize=9)
    ax.set_xlabel(f'{metric.replace("_", " ").title()} (%)')
    ax.set_title(f'Event Comparison: {metric.replace("_", " ").title()}')
    ax.axvline(x=0, color='black', linestyle='-', linewidth=0.5)

    # Add value labels
    for bar, value in zip(bars, values):
        width = bar.get_width()
        ax.text(width + 0.3, bar.get_y() + bar.get_height()/2,
                f'{value:.1f}%', va='center', fontsize=9)

    plt.tight_layout()

    if output_path:
        plt.savefig(output_path, dpi=150, bbox_inches='tight')
        print(f"Comparison chart saved to {output_path}")
    else:
        plt.show()

    plt.close()


def create_timeline_chart(
    analyses: list[dict],
    output_path: Optional[str] = None
) -> None:
    """
    Create a timeline showing events and their impact.

    Args:
        analyses: List of analysis dictionaries
        output_path: Path to save the chart
    """
    setup_style()

    # Sort by date
    sorted_analyses = sorted(analyses, key=lambda x: x.get("date", ""))

    fig, ax = plt.subplots(figsize=(14, 8))

    # Group by company
    companies = list(set(a.get("ticker", "") for a in sorted_analyses))
    colors = plt.cm.tab10(np.linspace(0, 1, len(companies)))
    company_colors = dict(zip(companies, colors))

    for i, analysis in enumerate(sorted_analyses):
        ticker = analysis.get("ticker", "")
        date = analysis.get("date", "")
        event = analysis.get("event", "")[:40]
        change = analysis.get("price_change_5d", 0) or 0

        color = company_colors.get(ticker, 'gray')

        # Plot point
        ax.scatter(i, change, s=150, c=[color], edgecolors='black', zorder=3)

        # Add label
        ax.annotate(f"{ticker}\n{date}\n{event}...",
                   (i, change), textcoords="offset points",
                   xytext=(0, 15 if change >= 0 else -30),
                   ha='center', fontsize=7, rotation=45)

    ax.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
    ax.set_ylabel('5-Day Price Change (%)')
    ax.set_title('Event Timeline with Market Reaction')

    # Legend
    handles = [plt.Line2D([0], [0], marker='o', color='w',
                          markerfacecolor=company_colors[c], markersize=10, label=c)
               for c in companies]
    ax.legend(handles=handles, loc='upper right')

    ax.set_xticks([])

    plt.tight_layout()

    if output_path:
        plt.savefig(output_path, dpi=150, bbox_inches='tight')
        print(f"Timeline chart saved to {output_path}")
    else:
        plt.show()

    plt.close()


if __name__ == "__main__":
    print("Visualizer Module")
    print("=" * 60)
    print("\nThis module provides charting functions.")
    print("Run the main analyzer to generate visualizations.")
