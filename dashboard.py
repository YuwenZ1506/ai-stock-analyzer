#!/usr/bin/env python3
"""
AI Stock Analyzer Dashboard

Interactive Streamlit dashboard for monitoring AI stocks and detecting events.
"""

import json
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# Add modules to path
sys.path.insert(0, str(Path(__file__).parent))

from modules.stock_fetcher import get_event_window_data, get_stock_data
from modules.news_collector import get_known_events, get_events_by_ticker
from modules.newsapi_collector import NewsAPICollector, format_article_for_display
from modules.event_detector import EventDetector, convert_to_event_format
from modules.llm_analyzer import get_llm, analyze_price_reaction


# Translations
TRANSLATIONS = {
    "en": {
        "page_title": "AI Stock Analyzer",
        "main_title": "AI Stock Analyzer Dashboard",
        "subtitle": "Monitor AI stocks and detect market-moving events",
        "controls": "Controls",
        "select_companies": "Select Companies",
        "news_lookback": "News Lookback (days)",
        "min_importance": "Min Event Importance",
        "auto_refresh": "Auto-refresh (5 min)",
        "auto_refresh_info": "Dashboard will refresh every 5 minutes",
        "refresh_now": "Refresh Now",
        "api_status": "API Status",
        "tab_live": "Live Monitor",
        "tab_comparison": "Comparison",
        "tab_analysis": "Event Analysis",
        "live_header": "Live News & Event Detection",
        "no_stock_data": "No stock data available for",
        "no_newsapi": "NewsAPI key not configured. Add to config.json or set NEWSAPI_KEY env variable.",
        "no_news": "No recent news found for",
        "recent_news": "Recent News",
        "articles": "articles",
        "source": "Source",
        "description": "Description",
        "read_more": "Read more",
        "detected_events": "Detected Major Events",
        "no_anthropic": "Anthropic API key not configured for event detection.",
        "analyzing": "Analyzing articles with LLM...",
        "no_events": "No major events detected above importance threshold",
        "importance": "Importance",
        "historical_events": "Historical Events",
        "no_historical": "No historical events for",
        "company_comparison": "Company Comparison",
        "no_comparison_events": "No events found for selected companies",
        "no_comparison_data": "No comparison data available",
        "returns_by_event": "5-Day Returns by Event",
        "avg_return_by_type": "Average 5-Day Return by Event Type",
        "event_analysis_header": "Historical Event Analysis",
        "select_event": "Select an event to analyze",
        "no_event_data": "No stock data available for this event",
        "change_5d": "5-Day Change",
        "change_10d": "10-Day Change",
        "change_20d": "20-Day Change",
        "returns_around": "Returns Around Event",
        "days_relative": "Days Relative to Event",
        "daily_return": "Daily Return (%)",
        "all_events": "All Historical Events",
        "last_updated": "Last updated",
        "data_source": "Data from Yahoo Finance & NewsAPI",
        "select_company": "Please select at least one company from the sidebar",
        "price_chart": "30 Day Price Chart",
        "price": "Price ($)",
        "date": "Date",
        "event": "Event",
        "event_type": "Event Type",
        "company": "Company",
        "avg_return": "Avg Return (%)",
        "language": "Language",
        "high": "High",
        "medium": "Medium",
        "low": "Low",
    },
    "zh": {
        "page_title": "AI股票分析器",
        "main_title": "AI股票分析仪表盘",
        "subtitle": "监控AI股票，检测重大市场事件",
        "controls": "控制面板",
        "select_companies": "选择公司",
        "news_lookback": "新闻回溯天数",
        "min_importance": "最低重要性",
        "auto_refresh": "自动刷新 (5分钟)",
        "auto_refresh_info": "仪表盘将每5分钟自动刷新",
        "refresh_now": "立即刷新",
        "api_status": "API状态",
        "tab_live": "实时监控",
        "tab_comparison": "对比分析",
        "tab_analysis": "事件分析",
        "live_header": "实时新闻与事件检测",
        "no_stock_data": "无法获取股票数据:",
        "no_newsapi": "NewsAPI密钥未配置，请在config.json中添加或设置NEWSAPI_KEY环境变量",
        "no_news": "未找到近期新闻:",
        "recent_news": "近期新闻",
        "articles": "篇文章",
        "source": "来源",
        "description": "描述",
        "read_more": "阅读更多",
        "detected_events": "检测到的重大事件",
        "no_anthropic": "未配置Anthropic API密钥，无法进行事件检测",
        "analyzing": "正在用LLM分析文章...",
        "no_events": "未检测到超过重要性阈值的重大事件",
        "importance": "重要性",
        "historical_events": "历史事件",
        "no_historical": "无历史事件:",
        "company_comparison": "公司对比",
        "no_comparison_events": "所选公司没有事件数据",
        "no_comparison_data": "无对比数据",
        "returns_by_event": "各事件5日收益",
        "avg_return_by_type": "按事件类型的平均5日收益",
        "event_analysis_header": "历史事件分析",
        "select_event": "选择要分析的事件",
        "no_event_data": "该事件无股票数据",
        "change_5d": "5日涨跌",
        "change_10d": "10日涨跌",
        "change_20d": "20日涨跌",
        "returns_around": "事件前后收益",
        "days_relative": "相对事件的天数",
        "daily_return": "日收益率 (%)",
        "all_events": "全部历史事件",
        "last_updated": "最后更新",
        "data_source": "数据来源: Yahoo Finance & NewsAPI",
        "select_company": "请在侧边栏选择至少一家公司",
        "price_chart": "30日价格走势",
        "price": "价格 ($)",
        "date": "日期",
        "event": "事件",
        "event_type": "事件类型",
        "company": "公司",
        "avg_return": "平均收益 (%)",
        "language": "语言",
        "high": "高",
        "medium": "中",
        "low": "低",
    }
}


def t(key: str) -> str:
    """Get translation for current language."""
    lang = st.session_state.get("language", "en")
    return TRANSLATIONS.get(lang, TRANSLATIONS["en"]).get(key, key)


# Page config
st.set_page_config(
    page_title="AI Stock Analyzer",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="expanded"
)


@st.cache_data(ttl=300)
def load_config():
    """Load configuration from config.json."""
    config_path = Path(__file__).parent / "config.json"
    with open(config_path) as f:
        return json.load(f)


@st.cache_data(ttl=60)
def fetch_news(api_key: str, ticker: str, days_back: int = 7):
    """Fetch news for a ticker."""
    collector = NewsAPICollector(api_key)
    return collector.get_company_news(ticker, days_back=days_back)


@st.cache_data(ttl=300)
def fetch_stock_data(ticker: str, days: int = 30):
    """Fetch stock price data."""
    from datetime import datetime, timedelta
    end_date = datetime.now().strftime("%Y-%m-%d")
    start_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
    df = get_stock_data(ticker, start_date, end_date)
    if not df.empty:
        df = df.set_index('Date')
    return df


def get_api_keys():
    """Get API keys from Streamlit secrets, config, or environment."""
    config = load_config()

    # Priority: st.secrets > env > config.json
    anthropic_key = (
        st.secrets.get("ANTHROPIC_API_KEY", None) or
        os.environ.get("ANTHROPIC_API_KEY") or
        config.get("api_keys", {}).get("anthropic_api_key")
    )
    newsapi_key = (
        st.secrets.get("NEWSAPI_KEY", None) or
        os.environ.get("NEWSAPI_KEY") or
        config.get("api_keys", {}).get("newsapi_key")
    )
    return anthropic_key, newsapi_key


def render_sidebar():
    """Render sidebar controls."""
    # Language selector at top
    if "language" not in st.session_state:
        st.session_state.language = "en"

    lang_options = {"English": "en", "中文": "zh"}
    selected_lang = st.sidebar.selectbox(
        t("language"),
        list(lang_options.keys()),
        index=0 if st.session_state.language == "en" else 1
    )
    if lang_options[selected_lang] != st.session_state.language:
        st.session_state.language = lang_options[selected_lang]
        st.rerun()

    st.sidebar.markdown("---")
    st.sidebar.title(t("controls"))

    # Company selection
    companies = ["NVDA", "MSFT", "GOOGL", "META", "AMZN", "AAPL"]
    selected_tickers = st.sidebar.multiselect(
        t("select_companies"),
        companies,
        default=["NVDA", "MSFT", "GOOGL"]
    )

    # Time range
    days_back = st.sidebar.slider(
        t("news_lookback"),
        min_value=1,
        max_value=30,
        value=7
    )

    # Event importance threshold
    min_importance = st.sidebar.slider(
        t("min_importance"),
        min_value=1,
        max_value=10,
        value=6
    )

    # Auto-refresh toggle
    auto_refresh = st.sidebar.checkbox(t("auto_refresh"), value=False)

    if auto_refresh:
        st.sidebar.info(t("auto_refresh_info"))
        if "last_refresh" not in st.session_state:
            st.session_state.last_refresh = datetime.now()

        elapsed = (datetime.now() - st.session_state.last_refresh).seconds
        if elapsed > 300:
            st.session_state.last_refresh = datetime.now()
            st.cache_data.clear()
            st.rerun()

    # Manual refresh button
    if st.sidebar.button(t("refresh_now")):
        st.cache_data.clear()
        st.rerun()

    return selected_tickers, days_back, min_importance, auto_refresh


def render_price_chart(ticker: str):
    """Render stock price chart."""
    stock_data = fetch_stock_data(ticker, days=30)

    if stock_data is None or stock_data.empty:
        st.warning(f"{t('no_stock_data')} {ticker}")
        return

    fig = go.Figure()

    fig.add_trace(go.Candlestick(
        x=stock_data.index,
        open=stock_data['Open'],
        high=stock_data['High'],
        low=stock_data['Low'],
        close=stock_data['Close'],
        name=ticker
    ))

    fig.update_layout(
        title=f"{ticker} - {t('price_chart')}",
        yaxis_title=t("price"),
        xaxis_title=t("date"),
        height=400,
        xaxis_rangeslider_visible=False
    )

    st.plotly_chart(fig, use_container_width=True)


def render_news_section(ticker: str, newsapi_key: str, days_back: int):
    """Render news section for a ticker."""
    if not newsapi_key:
        st.warning(t("no_newsapi"))
        return []

    articles = fetch_news(newsapi_key, ticker, days_back)

    if not articles:
        st.info(f"{t('no_news')} {ticker}")
        return []

    st.subheader(f"{t('recent_news')} ({len(articles)} {t('articles')})")

    for i, article in enumerate(articles[:10]):
        formatted = format_article_for_display(article)
        with st.expander(f"{formatted['published']} - {formatted['title'][:60]}..."):
            st.write(f"**{t('source')}:** {formatted['source']}")
            st.write(f"**{t('description')}:** {formatted['description']}")
            st.write(f"[{t('read_more')}]({formatted['url']})")

    return articles


def render_detected_events(
    articles: list,
    ticker: str,
    anthropic_key: str,
    min_importance: int
):
    """Detect and render major events."""
    if not anthropic_key:
        st.warning(t("no_anthropic"))
        return []

    if not articles:
        return []

    st.subheader(t("detected_events"))

    detector = EventDetector(anthropic_key)

    with st.spinner(t("analyzing")):
        articles_to_analyze = articles[:20]
        for article in articles_to_analyze:
            article["ticker"] = ticker

        major_events = detector.filter_major_events(
            articles_to_analyze,
            min_importance=min_importance
        )

    if not major_events:
        st.info(t("no_events"))
        return []

    for event in major_events:
        importance = event.get("importance", 0)
        event_type = event.get("event_type", "unknown")
        summary = event.get("summary", "")
        article = event.get("article", {})

        # Text label instead of emoji
        if importance >= 8:
            level = f"[{t('high')}]"
        elif importance >= 6:
            level = f"[{t('medium')}]"
        else:
            level = f"[{t('low')}]"

        st.markdown(f"""
        {level} **{event_type.replace('_', ' ').title()}** ({t('importance')}: {importance}/10)

        {summary}

        *{t('source')}: {article.get('source', 'Unknown')} | {article.get('published', '')}*

        ---
        """)

    return major_events


def render_historical_events(ticker: str):
    """Render historical events from database."""
    events = get_events_by_ticker(ticker)

    if not events:
        st.info(f"{t('no_historical')} {ticker}")
        return

    st.subheader(t("historical_events"))

    df = pd.DataFrame(events)
    df = df.sort_values("date", ascending=False)

    st.dataframe(
        df[["date", "event", "event_type", "importance"]],
        use_container_width=True,
        hide_index=True
    )


def render_event_analysis(event: dict, anthropic_key: str):
    """Render detailed analysis for an event."""
    ticker = event["ticker"]
    date = event["date"]

    stock_data = get_event_window_data(
        ticker=ticker,
        event_date=date,
        days_before=5,
        days_after=20
    )

    if not stock_data:
        st.warning(t("no_event_data"))
        return

    col1, col2, col3 = st.columns(3)

    change_5d = stock_data.get("price_change_5d")
    change_10d = stock_data.get("price_change_10d")
    change_20d = stock_data.get("price_change_20d")

    with col1:
        delta_color = "normal" if change_5d and change_5d >= 0 else "inverse"
        st.metric(t("change_5d"), f"{change_5d:.2f}%" if change_5d else "N/A", delta_color=delta_color)

    with col2:
        delta_color = "normal" if change_10d and change_10d >= 0 else "inverse"
        st.metric(t("change_10d"), f"{change_10d:.2f}%" if change_10d else "N/A", delta_color=delta_color)

    with col3:
        delta_color = "normal" if change_20d and change_20d >= 0 else "inverse"
        st.metric(t("change_20d"), f"{change_20d:.2f}%" if change_20d else "N/A", delta_color=delta_color)

    returns_before = stock_data.get("returns_before", [])
    returns_after = stock_data.get("returns_after", [])

    if returns_before and returns_after:
        days_before = list(range(-len(returns_before), 0))
        days_after = list(range(1, len(returns_after) + 1))

        all_days = days_before + [0] + days_after
        all_returns = returns_before + [0] + returns_after

        fig = go.Figure()
        colors = ['green' if r >= 0 else 'red' for r in all_returns]

        fig.add_trace(go.Bar(
            x=all_days,
            y=all_returns,
            marker_color=colors,
            name=t("daily_return")
        ))

        fig.add_vline(x=0, line_dash="dash", line_color="blue", annotation_text="Event")

        fig.update_layout(
            title=f"{t('returns_around')}: {event['event'][:50]}...",
            xaxis_title=t("days_relative"),
            yaxis_title=t("daily_return"),
            height=350
        )

        st.plotly_chart(fig, use_container_width=True)


def render_comparison_view(tickers: list):
    """Render comparison view across tickers."""
    st.header(t("company_comparison"))

    all_events = get_known_events()
    filtered_events = [e for e in all_events if e["ticker"] in tickers]

    if not filtered_events:
        st.info(t("no_comparison_events"))
        return

    comparison_data = []
    for event in filtered_events:
        stock_data = get_event_window_data(
            ticker=event["ticker"],
            event_date=event["date"],
            days_before=5,
            days_after=20
        )
        if stock_data:
            comparison_data.append({
                "ticker": event["ticker"],
                "event": event["event"][:40],
                "date": event["date"],
                "event_type": event["event_type"],
                "5d_return": stock_data.get("price_change_5d", 0) or 0,
                "20d_return": stock_data.get("price_change_20d", 0) or 0
            })

    if not comparison_data:
        st.warning(t("no_comparison_data"))
        return

    df = pd.DataFrame(comparison_data)

    fig = px.bar(
        df,
        x="event",
        y="5d_return",
        color="ticker",
        title=t("returns_by_event"),
        labels={"5d_return": t("daily_return"), "event": t("event")}
    )
    fig.update_layout(height=400, xaxis_tickangle=-45)
    st.plotly_chart(fig, use_container_width=True)

    if len(df) >= 3:
        pivot = df.pivot_table(
            values="5d_return",
            index="event_type",
            columns="ticker",
            aggfunc="mean"
        )

        fig2 = px.imshow(
            pivot,
            title=t("avg_return_by_type"),
            labels=dict(x=t("company"), y=t("event_type"), color=t("avg_return")),
            color_continuous_scale="RdYlGn",
            color_continuous_midpoint=0
        )
        st.plotly_chart(fig2, use_container_width=True)


def main():
    st.title(t("main_title"))
    st.markdown(f"*{t('subtitle')}*")

    anthropic_key, newsapi_key = get_api_keys()
    selected_tickers, days_back, min_importance, auto_refresh = render_sidebar()

    if not selected_tickers:
        st.warning(t("select_company"))
        return

    with st.sidebar:
        st.markdown("---")
        st.markdown(f"**{t('api_status')}:**")
        st.markdown(f"- Anthropic: {'OK' if anthropic_key else 'Missing'}")
        st.markdown(f"- NewsAPI: {'OK' if newsapi_key else 'Missing'}")

    tab1, tab2, tab3 = st.tabs([t("tab_live"), t("tab_comparison"), t("tab_analysis")])

    with tab1:
        st.header(t("live_header"))

        for ticker in selected_tickers:
            with st.container():
                st.markdown(f"## {ticker}")

                col1, col2 = st.columns([1, 1])

                with col1:
                    render_price_chart(ticker)

                with col2:
                    articles = render_news_section(ticker, newsapi_key, days_back)
                    if articles and anthropic_key:
                        detected = render_detected_events(
                            articles, ticker, anthropic_key, min_importance
                        )

                        if detected:
                            if "detected_events" not in st.session_state:
                                st.session_state.detected_events = {}
                            st.session_state.detected_events[ticker] = detected

                st.markdown("---")

    with tab2:
        render_comparison_view(selected_tickers)

    with tab3:
        st.header(t("event_analysis_header"))

        all_events = get_known_events()
        filtered_events = [e for e in all_events if e["ticker"] in selected_tickers]

        if filtered_events:
            event_labels = [
                f"{e['ticker']} - {e['date']} - {e['event'][:40]}"
                for e in filtered_events
            ]
            selected_idx = st.selectbox(
                t("select_event"),
                range(len(event_labels)),
                format_func=lambda i: event_labels[i]
            )

            selected_event = filtered_events[selected_idx]
            render_event_analysis(selected_event, anthropic_key)

            for ticker in selected_tickers:
                with st.expander(f"{t('all_events')} - {ticker}"):
                    render_historical_events(ticker)

    st.markdown("---")
    st.markdown(
        f"*{t('last_updated')}: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | "
        f"{t('data_source')}*"
    )


if __name__ == "__main__":
    main()
