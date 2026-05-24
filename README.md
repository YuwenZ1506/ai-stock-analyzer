# AI Stock Analyzer

分析头部AI公司重大新闻与股价变化的关系。

## 项目结构

```
ai-stock-analyzer/
├── analyzer.py           # 主程序入口
├── config.json           # 配置文件
├── requirements.txt      # 依赖
├── modules/
│   ├── stock_fetcher.py  # 股票数据获取 (yfinance)
│   ├── news_collector.py # 事件数据库
│   ├── llm_analyzer.py   # LLM分析 (LangChain + Claude)
│   └── visualizer.py     # 可视化图表
├── data/                 # 数据缓存
└── output/               # 分析结果输出
```

## 快速开始

### Step 1: 安装依赖

```bash
cd ~/Desktop/ai-stock-analyzer
pip install -r requirements.txt
```

### Step 2: 配置API密钥

编辑 `config.json`，添加你的 Anthropic API Key:

```json
"api_keys": {
    "anthropic_api_key": "your-api-key-here"
}
```

或者设置环境变量:
```bash
export ANTHROPIC_API_KEY="your-api-key-here"
```

### Step 3: 运行分析

```bash
# 完整分析（包含LLM）
python analyzer.py

# 快速分析（不使用LLM，仅股价数据）
python analyzer.py --quick

# 只分析单个公司
python analyzer.py --ticker NVDA
```

## 分析流程

### 1. 数据层
- **股价数据**: 使用 `yfinance` 获取历史股价
- **事件数据**: 内置的重大事件数据库 (2023-2024)

### 2. LLM分析层
使用 Claude 进行:
- **价格反应分析**: 判断市场是提前反应还是事后反应
- **模式识别**: 识别持续性、强度、方向
- **总结报告**: 生成综合分析报告

### 3. 可视化输出
- **比较图**: 各事件5日收益对比
- **热力图**: 事件类型 × 公司 的平均收益
- **时间线**: 事件序列及市场反应

## 内置事件数据

目前包含的事件类型:
- `product_launch`: 产品发布 (GTC, Gemini, Llama等)
- `earnings_report`: 财报发布
- `partnership`: 战略合作 (Microsoft-OpenAI等)
- `acquisition`: 收购
- `technical_breakthrough`: 技术突破

覆盖公司: NVDA, MSFT, GOOGL, META, AMZN

## 添加自定义事件

编辑 `modules/news_collector.py` 中的 `KNOWN_EVENTS` 列表:

```python
{
    "company": "NVIDIA",
    "ticker": "NVDA",
    "date": "2024-03-18",
    "event": "GTC 2024 Keynote",
    "event_type": "product_launch",
    "importance": 10
}
```

## 输出示例

运行后会在 `output/` 目录生成:
- `analysis_YYYYMMDD_HHMMSS.json` - 原始分析数据
- `comparison_*.png` - 事件对比图
- `heatmap_*.png` - 热力图
- `timeline_*.png` - 时间线图
- `report_*.md` - LLM生成的总结报告

## 下一步扩展

1. **添加更多事件**: 扩展 `KNOWN_EVENTS` 数据库
2. **实时新闻**: 集成 NewsAPI 获取实时新闻
3. **Web搜索**: 让 LLM 使用搜索工具发现新事件
4. **回测策略**: 基于分析结果构建交易策略

## 注意事项

- 股价数据来自 Yahoo Finance，可能有延迟
- LLM 分析基于 Claude 的知识截止日期
- 仅供研究参考，不构成投资建议
