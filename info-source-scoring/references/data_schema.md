# 数据格式规范 (Data Schema)

本文档定义了信息来源清洗及打分 Skill 中各数据结构的标准格式。

---

## 1. 原始信息条目 (Raw Item)

采集到的原始数据应遵循以下 JSON 格式：

```json
{
  "id": "item_20260415_001",
  "title": "阿里云通义千问Qwen3系列模型正式发布",
  "content": "4月15日，阿里云正式发布通义千问Qwen3系列...(正文内容)",
  "source_name": "36氪",
  "source_type": "科技媒体",
  "source_url": "https://36kr.com/p/xxxxx",
  "publish_date": "2026-04-15T09:30:00+08:00",
  "crawl_date": "2026-04-15T10:00:00+08:00",
  "mentioned_vendors": ["阿里云"],
  "content_type": "产品发布",
  "is_primary_source": false,
  "is_verified": true,
  "search_index_count": 45,
  "keyword_heat": 72,
  "search_engine_coverage": 0.8,
  "platform_count": 6,
  "social_interactions": 5200,
  "spread_speed_24h": 15,
  "keyword_relevance": 0.85,
  "is_exclusive": false,
  "is_first_report": false,
  "has_quantitative_data": true,
  "has_clear_conclusion": true,
  "content_length": 2800,
  "cross_validation_count": 3,
  "tags": ["大模型", "Qwen3", "产品发布"]
}
```

### 字段说明

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `id` | string | ✅ | 唯一标识符 |
| `title` | string | ✅ | 信息标题 |
| `content` | string | ✅ | 正文内容 |
| `source_name` | string | ✅ | 来源名称 |
| `source_type` | string | ⬚ | 来源类型 (自动推断) |
| `source_url` | string | ⬚ | 原文链接 |
| `publish_date` | string (ISO 8601) | ✅ | 发布时间 |
| `crawl_date` | string (ISO 8601) | ⬚ | 采集时间 |
| `mentioned_vendors` | string[] | ⬚ | 涉及的云厂商 (自动提取) |
| `content_type` | string | ⬚ | 内容类型 (自动分类) |
| `is_primary_source` | boolean | ⬚ | 是否一手信息 |
| `is_verified` | boolean | ⬚ | 来源是否认证 |
| `search_index_count` | number | ⬚ | 搜索引擎索引数 |
| `keyword_heat` | number (0-100) | ⬚ | 关键词搜索热度 |
| `search_engine_coverage` | number (0-1) | ⬚ | 多引擎覆盖度 |
| `platform_count` | number | ⬚ | 跨平台报道数 |
| `social_interactions` | number | ⬚ | 社交互动总量 |
| `spread_speed_24h` | number | ⬚ | 24h传播速度 |
| `keyword_relevance` | number (0-1) | ⬚ | 关键词相关度 |
| `is_exclusive` | boolean | ⬚ | 是否独家 |
| `is_first_report` | boolean | ⬚ | 是否首发报道 |
| `has_quantitative_data` | boolean | ⬚ | 是否含定量数据 |
| `has_clear_conclusion` | boolean | ⬚ | 是否有明确结论 |
| `content_length` | number | ⬚ | 内容字数 (自动计算) |
| `cross_validation_count` | number | ⬚ | 交叉验证来源数 |
| `tags` | string[] | ⬚ | 标签 |

> 标记为 ⬚ 的字段如缺失，清洗引擎会尝试自动推断或补全。

---

## 2. 打分结果 (Scored Item)

```json
{
  "item_id": "item_20260415_001",
  "title": "阿里云通义千问Qwen3系列模型正式发布",
  "rank": 1,
  "composite_score": 82.35,
  "confidence_level": "高可信",
  "cross_validated": true,
  "dimension_scores": {
    "geo_frequency": 75.0,
    "source_authority": 85.0,
    "platform_exposure": 68.0,
    "target_alignment": 92.0,
    "info_value": 78.0
  },
  "scoring_timestamp": "2026-04-15T10:30:00+08:00",
  "original_data": { "...原始数据..." }
}
```

### 置信度等级

| 分数范围 | 置信度 | 建议 |
|---------|--------|------|
| 85-100 | 极高可信 | 可直接用于决策参考 |
| 70-84 | 高可信 | 可作为重要参考 |
| 50-69 | 中等可信 | 建议交叉验证后使用 |
| 30-49 | 低可信 | 仅作参考，需验证 |
| 0-29 | 存疑 | 不建议直接使用 |

---

## 3. 用户反馈 (Feedback Entry)

```json
{
  "id": "fb_1_20260415153000",
  "item_id": "item_20260415_001",
  "action": "highlight",
  "reason": "信息有价值",
  "direction": 1,
  "timestamp": "2026-04-15T15:30:00+08:00",
  "dimension_scores": {
    "geo_frequency": 75.0,
    "source_authority": 85.0,
    "platform_exposure": 68.0,
    "target_alignment": 92.0,
    "info_value": 78.0
  },
  "metadata": {
    "source_name": "36氪",
    "content_type": "产品发布",
    "mentioned_vendors": ["阿里云"]
  }
}
```

### 反馈动作

| 动作 | 含义 | 归因选项 |
|------|------|---------|
| `highlight` | 用户认为有价值 | 信息有价值、数据准确、来源可靠、与目标高度相关、独家信息、战略参考价值高 |
| `delete` | 用户否决此信息 | 信息不真实、信息无价值、信息过时、来源不可靠、与目标无关、重复内容、营销软文、标题党、数据失实 |

---

## 4. 权重配置 (Weights)

```json
{
  "geo_frequency": 0.15,
  "source_authority": 0.30,
  "platform_exposure": 0.15,
  "target_alignment": 0.25,
  "info_value": 0.15
}
```

### 维度说明

| 维度 | 默认权重 | 说明 |
|------|---------|------|
| `geo_frequency` | 0.15 | GEO检索内容频次 — 信息在搜索引擎中的可见度 |
| `source_authority` | 0.30 | 内容来源权威性 — 来源的可信等级和影响力 |
| `platform_exposure` | 0.15 | 平台曝光数量 — 跨平台传播广度 |
| `target_alignment` | 0.25 | 与目标的对齐度 — 与云市场竞争分析的相关性 |
| `info_value` | 0.15 | 信息价值判断 — 时效性、独特性、可操作性 |

---

## 5. 反馈数据库 (Feedback DB)

```json
{
  "feedbacks": [],
  "weight_history": [],
  "source_blacklist": ["某营销号"],
  "source_whitelist": ["IDC", "Gartner"],
  "created_at": "2026-04-15T10:00:00+08:00",
  "last_updated": "2026-04-15T15:00:00+08:00"
}
```

| 字段 | 说明 |
|------|------|
| `feedbacks` | 所有用户反馈记录 |
| `weight_history` | 权重调整历史记录 |
| `source_blacklist` | 被多次否决的来源自动加入黑名单 |
| `source_whitelist` | 被多次认可的来源自动加入白名单 |
