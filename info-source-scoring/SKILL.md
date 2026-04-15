---
name: info-source-scoring
description: "信息来源清洗及打分 Skill，用于对云厂商情报数据进行多维度清洗、交叉验证、质量评分和精排。当需要对采集到的云厂商资讯进行来源清洗、质量评估、可信度打分、精排排序时，触发此 Skill。当需要记录用户对信息的认可或否决反馈并据此动态调整打分因子时，触发此 Skill。典型触发场景包括信息清洗、数据打分、来源验证、信息排序、反馈优化、权重调整。"
---

# 信息来源清洗及打分 Skill

## 概述

面向智能云市场情报场景的信息质量评估系统。对采集到的云厂商（阿里云、火山引擎、百度智能云、腾讯云、华为云、AWS、Azure、Google Cloud）情报数据进行：

1. **数据清洗** — 标准化、去重、交叉验证、字段补全
2. **多维度打分** — 五维加权评分体系，输出参考分数与置信等级
3. **用户反馈学习** — 通过 highlight/delete 反馈动态调整评分因子

## 工作流程

### 第一步：数据清洗

对原始采集数据执行清洗管线：

```bash
python3 {SKILL_DIR}/scripts/cleanse_engine.py --input RAW_DATA.json --output CLEANED_DATA.json
```

清洗管线自动执行：
- **来源标准化**：统一厂商名称、媒体名称（如 "alicloud" → "阿里云"）
- **文本清洗**：去除HTML标签、零宽字符、多余空白
- **智能去重**：基于内容指纹 + 文本相似度（默认阈值0.75）双重去重
- **交叉验证**：同一事件被多个独立来源报道时自动标记并计入验证分
- **字段补全**：自动提取涉及厂商、分类内容类型、判断是否含定量数据

清洗时优先保留以下来源的数据：
- 云厂商官网、官方博客、新闻稿
- 权威机构：Gartner、IDC、Omdia、沙利文、信通院、Synergy、Canalys
- 白皮书、官方财报
- 云厂商大会、发布会相关新闻

来源权威性的详细分级标准，参阅 `references/authority_tiers.md`。

### 第二步：多维度打分

对清洗后的数据执行打分与精排：

```bash
python3 {SKILL_DIR}/scripts/score_engine.py --input CLEANED_DATA.json --output SCORED_RESULTS.json
```

可选自定义权重：

```bash
python3 {SKILL_DIR}/scripts/score_engine.py --input CLEANED_DATA.json --weights WEIGHTS.json --output SCORED_RESULTS.json
```

**五维评分体系：**

| 维度 | 默认权重 | 评估内容 |
|------|---------|---------|
| `geo_frequency` | 0.15 | GEO检索内容频次：搜索引擎索引数、关键词搜索热度、多引擎覆盖度 |
| `source_authority` | 0.30 | 内容来源权威性：T1-T5来源分级、一手信息加成、机构认证加成 |
| `platform_exposure` | 0.15 | 平台曝光数量：跨平台报道数、社交互动量、传播速度 |
| `target_alignment` | 0.25 | 目标对齐度：涉及目标厂商、内容类型匹配、关键词相关度 |
| `info_value` | 0.15 | 信息价值：时效性、独特性、可操作性（含数据/结论）、内容深度 |

打分结果包含：
- `composite_score`：0-100 综合分
- `confidence_level`：极高可信(85+) / 高可信(70+) / 中等可信(50+) / 低可信(30+) / 存疑(30以下)
- `dimension_scores`：各维度明细分
- `cross_validated`：是否经过交叉验证

数据结构的完整定义，参阅 `references/data_schema.md`。

### 第三步：用户反馈与动态调参

#### 记录反馈

当用户对某条信息进行 highlight（标记重要）或 delete（删除/否决）操作时：

```bash
python3 {SKILL_DIR}/scripts/feedback_engine.py record \
  --item-id ITEM_ID \
  --action highlight|delete \
  --reason "归因原因" \
  --scores '{"geo_frequency":75,"source_authority":85,...}' \
  --metadata '{"source_name":"36氪","content_type":"产品发布"}' \
  --feedback-db FEEDBACK_DB.json
```

**反馈归因选项：**

- highlight 归因：信息有价值、数据准确、来源可靠、与目标高度相关、独家信息、战略参考价值高
- delete 归因：信息不真实、信息无价值、信息过时、来源不可靠、与目标无关、重复内容、营销软文、标题党、数据失实

#### 调整权重

累积足够反馈（≥5条）后，基于反馈自动计算权重调整：

```bash
python3 {SKILL_DIR}/scripts/feedback_engine.py adjust \
  --feedback-db FEEDBACK_DB.json \
  --weights CURRENT_WEIGHTS.json \
  --output ADJUSTED_WEIGHTS.json
```

调整机制：
- 对 highlight 的条目：高分维度的权重增大
- 对 delete 的条目：高分维度的权重减小
- 时间衰减：越新的反馈影响越大
- 权重约束：每维度权重在 [0.05, 0.50] 范围内，总和归一化为1
- 自动维护来源黑白名单：连续3次delete同一来源 → 加入黑名单

#### 查看反馈统计

```bash
python3 {SKILL_DIR}/scripts/feedback_engine.py stats --feedback-db FEEDBACK_DB.json
```

## 完整管线示例

执行完整的清洗 → 打分 → 反馈循环：

```bash
# 1. 清洗原始数据
python3 {SKILL_DIR}/scripts/cleanse_engine.py \
  --input raw_news.json \
  --output cleaned_news.json

# 2. 打分精排
python3 {SKILL_DIR}/scripts/score_engine.py \
  --input cleaned_news.json \
  --output scored_news.json

# 3. (用户操作后) 记录反馈
python3 {SKILL_DIR}/scripts/feedback_engine.py record \
  --item-id item_001 --action highlight --reason "数据准确" \
  --scores '{"geo_frequency":75,"source_authority":90,"platform_exposure":60,"target_alignment":85,"info_value":80}' \
  --feedback-db feedback.json

# 4. 累积反馈后调整权重
python3 {SKILL_DIR}/scripts/feedback_engine.py adjust \
  --feedback-db feedback.json \
  --weights current_weights.json \
  --output new_weights.json

# 5. 使用新权重重新打分
python3 {SKILL_DIR}/scripts/score_engine.py \
  --input cleaned_news.json \
  --weights new_weights.json \
  --output rescored_news.json
```

## 在看板中集成

在前端看板中，将此 Skill 的评分结果用于：
- 资讯列表的排序依据（按 composite_score 降序）
- 每条资讯旁展示信度等级标签
- 提供 highlight/delete 交互按钮收集反馈
- 定期（或每次有新反馈时）执行权重调整

## 注意事项

- 所有脚本使用 Python 3.9+ 标准库，无需额外安装依赖
- 反馈数据库（feedback_db.json）应持久化保存，跨 session 累积
- 权重调整需至少5条有效反馈才会触发，置信度≥0.6时才实际应用
- 来源权威性分级可根据团队实际需求在 `references/authority_tiers.md` 中自行调整
