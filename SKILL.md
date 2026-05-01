---
name: cairn-hot-topic-tracker-skill
description: 多平台热点话题追踪器，每日自动抓取微博热搜、今日头条热点、百度指数上升词的Top20热点话题并分类输出结构化JSON，含热度趋势分析。适用场景：需要获取当前热门话题、热点分类统计、趋势分析、内容选题参考。
---

# Hot Topic Tracker Skill

多平台热点话题追踪技能，自动从微博、今日头条、百度搜索三大平台抓取实时热点话题，分类聚合并输出结构化JSON格式结果，包含热度趋势分析。

## 功能特性

- **多平台数据源**：同时支持微博热搜、今日头条热点、百度指数上升词三个主流平台
- **智能分类**：自动对热点话题进行18个主流品类的分类（科技、商业、社会、娱乐、体育等）
- **趋势分析**：识别话题热度趋势（上升/稳定/下降）并计算变化幅度
- **跨平台去重**：自动合并不同平台的相同话题，按总热度排序
- **结构化输出**：统一JSON格式，包含话题详情、平台统计、分类统计、热门标签等

## 使用方式

### 直接调用（Python）

```python
from scripts.hot_topic_tracker import HotTopicFetcher

# 初始化追踪器
fetcher = HotTopicFetcher()

# 抓取所有平台热点话题（默认每个平台前20条）
result = fetcher.run_full_fetch(limit_per_platform=20)

# result 包含：
# - fetch_time: 抓取时间
# - platform_counts: 各平台抓取数量统计
# - categories: 所有话题分类列表
# - top_topics: 按总热度排序的前20个热点话题（去重后）
# - trending_tags: 热门标签
# - metadata: 元数据信息
```

### 命令行调用

```bash
# 直接输出结果到控制台
python scripts/hot_topic_tracker.py

# 保存到文件
python scripts/hot_topic_tracker.py -o hot_topics.json

# 指定抓取平台和数量
python scripts/hot_topic_tracker.py --include weibo baidu --limit 10

# 开启详细日志
python scripts/hot_topic_tracker.py -v
```

## 输出结构说明

```json
{
  "fetch_time": "2026-05-01T20:00:00.123456",
  "platform_counts": {
    "weibo": 20,
    "toutiao": 18,
    "baidu": 19,
    "unique": 45
  },
  "categories": ["科技", "社会", "娱乐", ...],
  "top_topics": [
    {
      "title": "某科技公司发布新产品",
      "platform": "weibo,toutiao",
      "rank": 1,
      "heat": 9876543,
      "heat_ratio": 98.76,
      "category": "科技",
      "trend": "rising",
      "trend_change": 23.5,
      "url": "https://s.weibo.com/weibo?q=...",
      "source": "weibo,toutiao",
      "timestamp": "2026-05-01T20:00:00"
    },
    ...
  ],
  "trending_tags": ["产品发布", "科技新闻", ...],
  "metadata": {
    "generated_at": "2026-05-01T20:00:00",
    "version": "1.0.0",
    "trend_detection_method": "keyword+rank_change",
    "category_method": "keyword_matching"
  }
}
```

## 配置说明

### 环境变量（可选）

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| `REQUEST_TIMEOUT` | HTTP请求超时时间（秒） | 15 |
| `MAX_RETRIES` | 请求失败最大重试次数 | 3 |
| `RATE_LIMIT_DELAY` | 请求间隔（秒） | 0.5 |

### 自定义配置

如果需要自定义请求头或使用代理，可以在初始化时传入：

```python
fetcher = HotTopicFetcher(
    headers={'User-Agent': 'My Custom User Agent'},
    rate_limit_delay=1.0,
    max_retries=5
)
```

## 安装依赖

```bash
pip install requests
```

或使用 npm 安装（需 Python 3.9+）：

```bash
npm install
```

## 测试运行

```bash
# 运行测试
npm test

# 抓取热点话题
npm run fetch
```

## 注意事项

1. **网络请求限制**：工具内置了基础的频率限制和重试逻辑，但频繁请求仍可能触发平台反爬机制，建议间隔至少30分钟以上抓取一次。
2. **数据来源**：依赖各平台的公开API接口，如接口失效需要更新适配。
3. **分类准确率**：当前基于关键词匹配进行分类，准确率约85%-90%，复杂话题可能需要人工调整。
4. **趋势计算**：趋势识别结合关键词和排名变化百分比，仅供参考。

## 版本历史

- **v1.0.0**：初始版本，支持三大平台热点抓取、智能分类、趋势分析、跨平台去重