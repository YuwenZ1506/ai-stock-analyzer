# 用 Python + Claude 打造 AI 股票分析仪表盘：实时监控科技巨头的重大事件

> 当 NVIDIA 发布新芯片、Google 推出 Gemini、Meta 开源 Llama 时，股价会怎么反应？我用 Python 做了一个自动化分析工具来回答这个问题。

---

## 起因

作为一个关注 AI 赛道的投资者，我经常面临一个问题：**重大新闻出来后，到底该不该买？**

市场反应往往很复杂：
- 有时候利好消息股价反而跌（利好出尽？）
- 有时候坏消息股价涨（预期差？）
- 有时候消息出来前就已经涨完了（内幕交易？提前定价？）

手动去查历史数据太麻烦了。于是我决定做一个自动化工具，用数据说话。

---

## 最终效果

先看成品。这是一个基于 Streamlit 的 Web 仪表盘：

**实时监控页面：**
- 左侧：30 日 K 线图
- 右侧：实时新闻 + LLM 自动识别重大事件

**对比分析页面：**
- 柱状图：各公司历史事件的 5 日收益对比
- 热力图：事件类型 vs 公司的平均收益矩阵

**事件分析页面：**
- 选择任意历史事件
- 查看事件前后的日收益分布
- 5/10/20 日累计涨跌幅

支持中英文切换，自动刷新检测新事件。

---

## 技术架构

```
ai-stock-analyzer/
├── dashboard.py          # Streamlit 主程序
├── config.json           # 配置文件（API keys）
├── modules/
│   ├── stock_fetcher.py  # yfinance 获取股价
│   ├── news_collector.py # 历史事件数据库
│   ├── newsapi_collector.py  # NewsAPI 实时新闻
│   ├── event_detector.py # LLM 事件检测
│   ├── llm_analyzer.py   # Claude 分析模块
│   └── visualizer.py     # 可视化图表
└── output/               # 分析报告输出
```

核心依赖：
- **yfinance**：免费获取 Yahoo Finance 股价数据
- **NewsAPI**：实时新闻聚合
- **LangChain + Claude**：LLM 分析和事件分类
- **Streamlit + Plotly**：交互式 Web 界面

---

## 核心代码解析

### 1. 获取事件窗口数据

分析一个事件对股价的影响，需要获取事件前后的股价数据：

```python
def get_event_window_data(
    ticker: str,
    event_date: str,
    days_before: int = 5,
    days_after: int = 20
) -> dict:
    """获取事件前后的股价数据"""

    # 用 yfinance 获取数据
    stock = yf.Ticker(ticker)
    df = stock.history(start=start_date, end=end_date)

    # 计算日收益率
    df["Returns"] = df["Close"].pct_change() * 100

    # 计算累计涨跌幅
    return {
        "event_price": event_price,
        "returns_before": returns_before,  # 事件前的日收益
        "returns_after": returns_after,    # 事件后的日收益
        "price_change_5d": get_price_change(5),
        "price_change_10d": get_price_change(10),
        "price_change_20d": get_price_change(20),
    }
```

### 2. 用 LLM 自动识别重大事件

NewsAPI 返回的新闻很多是噪音。用 Claude 来过滤：

```python
class EventDetector:
    SYSTEM_PROMPT = """你是一个金融分析师，专注于AI/科技股。
    判断新闻是否代表重大市场事件。

    重大事件包括：
    - 产品发布（新芯片、AI模型、重大软件）
    - 财报和业绩指引变化
    - 重大合作或收购
    - 高管变动
    - 监管新闻
    - 技术突破

    返回 JSON：
    {
        "is_major_event": true/false,
        "event_type": "product_launch|earnings|...",
        "importance": 1-10,
        "summary": "一句话总结"
    }
    """

    def evaluate_article(self, article: dict) -> dict:
        response = self.llm.invoke([
            SystemMessage(content=self.SYSTEM_PROMPT),
            HumanMessage(content=f"评估这条新闻: {article['title']}")
        ])
        return json.loads(response.content)
```

### 3. 实时监控与自动刷新

Streamlit 的 `st.cache_data` 配合定时刷新：

```python
@st.cache_data(ttl=60)  # 缓存 1 分钟
def fetch_news(api_key: str, ticker: str, days_back: int = 7):
    collector = NewsAPICollector(api_key)
    return collector.get_company_news(ticker, days_back=days_back)

# 自动刷新逻辑
if auto_refresh:
    elapsed = (datetime.now() - st.session_state.last_refresh).seconds
    if elapsed > 300:  # 5 分钟
        st.cache_data.clear()
        st.rerun()
```

### 4. 多语言支持

用一个翻译字典实现中英文切换：

```python
TRANSLATIONS = {
    "en": {
        "main_title": "AI Stock Analyzer Dashboard",
        "tab_live": "Live Monitor",
        ...
    },
    "zh": {
        "main_title": "AI股票分析仪表盘",
        "tab_live": "实时监控",
        ...
    }
}

def t(key: str) -> str:
    lang = st.session_state.get("language", "en")
    return TRANSLATIONS[lang].get(key, key)
```

---

## 一些有意思的发现

跑了一下历史数据，发现几个现象：

**1. NVIDIA 的 GTC 大会效应明显**

2024 年 3 月 GTC 发布 Blackwell 后，5 日涨幅超过 10%。但 2023 年 GTC 的反应相对平淡。可能是因为 2024 年 AI 热度更高？

**2. 财报反应两极分化**

同样是超预期的财报：
- 有些公司涨 5%+
- 有些公司反而跌（"利好出尽"）

关键可能不是财报本身，而是**相对于市场预期的差值**。

**3. 收购消息的不确定性**

Microsoft 收购 Activision 的漫长过程中，每次监管新闻都会引发波动，但方向不一定。

---

## 如何使用

### 安装

```bash
cd ai-stock-analyzer
pip install -r requirements.txt
```

### 配置 API Keys

编辑 `config.json`：

```json
{
    "api_keys": {
        "anthropic_api_key": "sk-ant-...",
        "newsapi_key": "your-newsapi-key"
    }
}
```

### 启动仪表盘

```bash
streamlit run dashboard.py
```

浏览器打开 `http://localhost:8501`。

### 命令行分析

也可以不用 Web 界面，直接跑命令行：

```bash
# 完整分析（包含 LLM）
python analyzer.py

# 快速分析（不调用 LLM）
python analyzer.py --quick

# 只分析单个公司
python analyzer.py --ticker NVDA
```

---

## 后续计划

这个项目还比较初级，后续想加的功能：

1. **更多数据源**：接入 Twitter/X、Reddit、财报电话会议
2. **情感分析**：不只是识别事件，还要分析市场情绪
3. **回测框架**：基于历史模式构建交易策略
4. **告警系统**：检测到重大事件时推送通知

---

## 总结

这个项目展示了如何用 Python 生态快速搭建一个数据分析工具：

- **yfinance**：零成本获取股价数据
- **NewsAPI**：实时新闻聚合
- **LangChain + Claude**：让 LLM 做繁重的分析工作
- **Streamlit**：几百行代码搞定交互式 Web 界面

代码已开源，欢迎 Star 和 PR。

---

*本文仅供技术交流，不构成投资建议。股市有风险，入市需谨慎。*
