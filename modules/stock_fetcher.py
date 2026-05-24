"""
Stock Data Fetcher Module

Uses yfinance to fetch historical stock prices for analysis.
"""

import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
from typing import Optional


def get_stock_data(
    ticker: str,
    start_date: str,
    end_date: str
) -> pd.DataFrame:
    """
    Fetch historical stock data for a given ticker.

    Args:
        ticker: Stock ticker symbol (e.g., "NVDA")
        start_date: Start date in "YYYY-MM-DD" format
        end_date: End date in "YYYY-MM-DD" format

    Returns:
        DataFrame with columns: Date, Open, High, Low, Close, Volume, Returns
    """
    stock = yf.Ticker(ticker)
    df = stock.history(start=start_date, end=end_date)

    if df.empty:
        print(f"Warning: No data found for {ticker}")
        return pd.DataFrame()

    # Reset index to make Date a column
    df = df.reset_index()

    # Calculate daily returns
    df["Returns"] = df["Close"].pct_change() * 100  # Percentage returns

    # Keep only relevant columns
    df = df[["Date", "Open", "High", "Low", "Close", "Volume", "Returns"]]

    return df


def get_event_window_data(
    ticker: str,
    event_date: str,
    days_before: int = 5,
    days_after: int = 20
) -> dict:
    """
    Get stock data around a specific event date.

    Args:
        ticker: Stock ticker symbol
        event_date: Event date in "YYYY-MM-DD" format
        days_before: Trading days before event to include
        days_after: Trading days after event to include

    Returns:
        Dictionary containing:
        - event_date: The event date
        - data: DataFrame with price data
        - returns_before: List of returns T-5 to T-1
        - returns_after: List of returns T+1 to T+20
        - price_change_5d: Percentage change T to T+5
        - price_change_10d: Percentage change T to T+10
        - price_change_20d: Percentage change T to T+20
    """
    # Add buffer days for weekends/holidays
    event_dt = datetime.strptime(event_date, "%Y-%m-%d")
    start_dt = event_dt - timedelta(days=days_before + 10)  # Buffer for weekends
    end_dt = event_dt + timedelta(days=days_after + 10)

    df = get_stock_data(
        ticker,
        start_dt.strftime("%Y-%m-%d"),
        end_dt.strftime("%Y-%m-%d")
    )

    if df.empty:
        return None

    # Convert Date column to datetime for comparison
    df["Date"] = pd.to_datetime(df["Date"]).dt.tz_localize(None)
    event_dt = pd.to_datetime(event_date)

    # Find the closest trading day to the event
    df["date_diff"] = abs(df["Date"] - event_dt)
    event_idx = df["date_diff"].idxmin()
    event_row = df.loc[event_idx]

    # Get indices for before and after
    before_start = max(0, event_idx - days_before)
    after_end = min(len(df) - 1, event_idx + days_after)

    # Extract returns
    returns_before = df.loc[before_start:event_idx - 1, "Returns"].tolist() if event_idx > 0 else []
    returns_after = df.loc[event_idx + 1:after_end, "Returns"].tolist()

    # Calculate cumulative price changes
    event_price = event_row["Close"]

    def get_price_change(days_forward):
        target_idx = event_idx + days_forward
        if target_idx <= after_end and target_idx < len(df):
            future_price = df.loc[target_idx, "Close"]
            return ((future_price - event_price) / event_price) * 100
        return None

    return {
        "event_date": event_date,
        "ticker": ticker,
        "event_price": event_price,
        "data": df.loc[before_start:after_end].copy(),
        "returns_before": returns_before,
        "returns_after": returns_after,
        "price_change_5d": get_price_change(5),
        "price_change_10d": get_price_change(10),
        "price_change_20d": get_price_change(20),
    }


def get_market_benchmark(
    start_date: str,
    end_date: str,
    benchmark: str = "SPY"
) -> pd.DataFrame:
    """
    Fetch market benchmark data (default: S&P 500 ETF).

    Args:
        start_date: Start date
        end_date: End date
        benchmark: Benchmark ticker (default SPY)

    Returns:
        DataFrame with benchmark data
    """
    return get_stock_data(benchmark, start_date, end_date)


if __name__ == "__main__":
    # Test the module
    print("Testing stock fetcher...")

    # Test basic fetch
    df = get_stock_data("NVDA", "2024-01-01", "2024-03-01")
    print(f"\nNVDA data shape: {df.shape}")
    print(df.head())

    # Test event window
    event_data = get_event_window_data("NVDA", "2024-02-21", days_before=5, days_after=10)
    if event_data:
        print(f"\nEvent window data:")
        print(f"  Event price: ${event_data['event_price']:.2f}")
        print(f"  5-day change: {event_data['price_change_5d']:.2f}%")
        print(f"  Returns after: {event_data['returns_after'][:5]}")
