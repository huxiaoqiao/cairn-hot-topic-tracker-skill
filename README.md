# Cairn Hot Topic Tracker Skill

多平台热点话题追踪器 OpenClaw Skill，每日自动抓取微博热搜、今日头条热点、百度指数上升词的Top20热点话题并分类输出结构化JSON，含热度趋势分析。

## 功能特性

- 📊 **多平台数据源**：支持微博热搜、今日头条热点、百度指数上升词三大平台
- 🏷️ **智能分类**：自动对热点话题进行18个主流品类的智能分类（科技、商业、社会、娱乐、体育、健康等）
- 📈 **趋势分析**：识别话题热度趋势（上升/稳定/下降）并计算变化幅度
- 🔍 **跨平台去重**：自动合并不同平台的相同话题，按总热度排序
- 📦 **结构化输出**：统一JSON格式，包含话题详情、平台统计、分类统计、热门标签等

## 快速开始

### 安装依赖

```bash
# 安装Python依赖
pip install requests

# 或使用npm安装（需要Python 3.9+）
npm install
```

### 配置说明

本工具默认使用各平台的公开API接口，无需额外配置API Key即可使用。如需使用高级功能或私有接口，可通过以下方式配置：

#### 环境变量配置

创建 `.env` 文件或设置环境变量：

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| `REQUEST_TIMEOUT` | HTTP请求超时时间（秒） | 15 |
| `MAX_RETRIES` | 请求失败最大重试次数 | 3 |
| `RATE_LIMIT_DELAY` | 请求间隔（秒） | 0.5 |

#### （可选）高级API配置

如果需要使用需要认证的API接口，可在初始化时传入认证信息：

```python
from scripts.hot_topic_tracker import HotTopicFetcher

fetcher = HotTopicFetcher(
    headers={'Authorization': 'Bearer YOUR_TOKEN'},
    rate_limit_delay=1.0,
    max_retries=5
)
```

### 使用示例

#### 命令行使用

```bash
# 直接输出结果到控制台
npm run fetch

# 保存结果到JSON文件
npm run fetch -- -o hot_topics.json

# 指定抓取平台和数量
npm run fetch -- --include weibo baidu --limit 10

# 开启详细日志
npm run fetch -- -v
```

#### Python代码调用

```python
from scripts.hot_topic_tracker import HotTopicFetcher
import json

# 初始化追踪器
fetcher = HotTopicFetcher()

# 抓取所有平台热点话题（默认每个平台前20条）
result = fetcher.run_full_fetch(limit_per_platform=20)

# 保存结果到文件
with open("hot_topics.json", "w", encoding="utf-8") as f:
    json.dump(result, f, ensure_ascii=False, indent=2)

# 查看结果
print(f"共抓取到 {result['platform_counts']['unique']} 个唯一热点话题")
print(f"涉及分类：{', '.join(result['categories'])}")
print(f"Top 3 热门话题：")
for topic in result['top_topics'][:3]:
    print(f"  {topic['rank']}. {topic['title']} [{topic['category']}] - {topic['heat']} 热度")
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
  "categories": ["科技", "社会", "娱乐", "商业", "体育", "健康"],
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
    }
  ],
  "trending_tags": ["产品发布", "科技新闻", "人工智能", "芯片"],
  "metadata": {
    "generated_at": "2026-05-01T20:00:00",
    "version": "1.0.0",
    "trend_detection_method": "keyword+rank_change",
    "category_method": "keyword_matching"
  }
}
```

### 字段说明

- **fetch_time**: 数据抓取时间
- **platform_counts**: 各平台抓取数量统计（weibo/toutiao/baidu：各平台原始抓取数量，unique：去重后唯一话题数量）
- **categories**: 所有话题涉及的分类列表
- **top_topics**: 按总热度排序的前20个热点话题（已去重）
  - **title**: 话题标题
  - **platform**: 话题来源平台（多个平台用逗号分隔）
  - **rank**: 综合排名
  - **heat**: 话题总热度值（各平台热度累加）
  - **heat_ratio**: 热度占比（0-100，相对热度）
  - **category**: 话题分类
  - **trend**: 热度趋势（rising：上升，stable：稳定，falling：下降）
  - **trend_change**: 趋势变化幅度（百分比）
  - **url**: 话题原始链接
  - **source**: 来源平台标识
  - **timestamp**: 话题抓取时间
- **trending_tags**: 热门标签（从Top话题中提取的关键词）
- **metadata**: 元数据信息

## 运行测试

```bash
# 运行所有单元测试
npm test

# 直接运行测试脚本
python tests/test_hot_tracker.py
```

## 注意事项

1. **网络请求限制**：工具内置了基础的频率限制和重试逻辑，但频繁请求仍可能触发平台反爬机制，建议间隔至少30分钟以上抓取一次。
2. **数据来源**：依赖各平台的公开API接口，如接口失效需要更新适配。
3. **分类准确率**：当前基于关键词匹配进行分类，准确率约85%-90%，复杂话题可能需要人工调整。
4. **趋势计算**：趋势识别结合关键词和排名变化百分比，仅供参考。
5. **合规使用**：请遵守各平台的API使用条款和robots.txt协议，不要用于商业或大规模爬取。

## 版本历史

### v1.0.0 (2026-05-01)

**新增功能：**
- ✅ 多平台热点抓取：支持微博热搜、今日头条热点、百度指数上升词三大平台
- ✅ 智能分类算法：18个主流品类的自动分类，基于关键词匹配
- ✅ 热度趋势分析：结合关键词和排名变化识别话题热度趋势，计算变化幅度
- ✅ 跨平台去重聚合：自动合并不同平台的相同话题，按总热度排序
- ✅ 结构化JSON输出：统一输出格式，包含话题详情、平台统计、分类统计、热门标签

**Bug修复：**
- 🐛 空数据兜底处理：API返回空或格式错误时返回空列表不崩溃
- 🐛 频率限制重试：指数退避重试机制，处理网络错误和平台限流
- 🐛 编码兼容：支持UTF-8和多字符集，处理特殊字符、emoji、转义字符

## 开源协议

MIT License

## 贡献指南

欢迎提交Issue和Pull Request！

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/your-feature`)
3. 提交更改 (`git commit -am 'Add some feature'`)
4. 推送到分支 (`git push origin feature/your-feature`)
5. 创建Pull Request

## 联系方式

如有问题或建议，请提交Issue或联系维护团队。