# ☁️ Cloud Intel — 智能云市场情报看板

> **让 AI 帮你盯竞品，让数据替你找发声点。**

## 📖 背景

先前参与腾讯 AI 峰会的筹备阶段时，我们对线索的信息收集主要是通过桌面调研的 research 形式来完成。然而 AI 时代过高的信息密度和过快的迭代频率对相关资讯的收集速率要求也相应提高，市场中台本身对于信息的时效性要求也较高，且无论是自办大会的整合营销还是其他营销形式，找到合适的数据口径和发声点一直是市场中台的重要工作内容。

因此笔者尝试将先前信息收集和可视化的过程以自动化的形式呈现，vibe coding 了这样的一个小工具；同时考虑到信息价值判定与推荐的可操作性，将信息资源清洗与打分的过程编写成一个 Skill，使其可以根据用户的反馈（highlight、delete 以及相关归因）进行推荐策略的优化。本产品希望产出一个可复用的经验和路径，帮助其他中台同学完成竞品资讯的实时监控和打分。

## 🏗 整体架构

```
┌─────────────────────────────────────────────────────────────┐
│                        用户界面 (Next.js 16)                  │
│   总览仪表盘 │ 近期资讯 │ 数据对比 │ 重要发声 │ 策略建议 │ 反馈中心   │
└──────────────────────────┬──────────────────────────────────┘
                           │ REST API
┌──────────────────────────▼──────────────────────────────────┐
│                      后端服务 (FastAPI)                       │
│  ┌─────────────┐  ┌─────────────┐  ┌──────────────────┐    │
│  │  清洗引擎     │  │  打分引擎     │  │  反馈学习引擎      │    │
│  │  去重/验证    │→│  五维评分     │→│  权重动态调整      │    │
│  └─────────────┘  └─────────────┘  └──────────────────┘    │
└──────────────────────────┬──────────────────────────────────┘
                           │
              ┌────────────▼────────────┐
              │     SQLite 数据库        │
              │  资讯/评分/反馈/权重/名单  │
              └─────────────────────────┘
```

## ✨ 核心功能

### 📰 近期资讯
- 聚合 8 家云厂商（阿里云、火山引擎、百度智能云、腾讯云、华为云、AWS、Azure、Google Cloud）公开资讯
- 覆盖官网公告、社交媒体、白皮书、大会新闻等多种来源
- 按信息质量评分自动排序，支持按厂商筛选

### 📊 数据对比
- **饼图** — IaaS 市场份额占比
- **环形图** — SaaS 市场份额占比
- **柱状图** — 全球云市场份额
- **水平柱状图** — Token 调用量对比
- **堆叠柱状图** — IaaS vs SaaS 综合对比
- **雷达图** — 多维度综合实力对比
- 所有图表标注数据口径来源，以季度为单位更新

### 🎙 重要发声
- 时间轴展示各厂商在公开大会上的重要论断、战略信号、产品发布
- 支持按厂商筛选，标注重要性等级

### 💡 策略建议
- 结合资讯、数据与发声，梳理腾讯云当前发声口径
- 提供价格应对、差异化竞争、生态建设、舆论引导四大策略方向

### 🔄 信息清洗与打分闭环

这是本项目的核心差异化能力，以独立 Skill 的形式实现：

```
数据采集 → 清洗去重 → 五维打分 → 用户反馈 → 权重动态调整 → 重新打分
                                       ↑
                  highlight / delete + 归因 ←── 前端反馈按钮
```

**五维打分体系：**

| 维度 | 权重 | 说明 |
|------|------|------|
| GEO 检索频次 | 15% | 该信息在搜索引擎中的曝光频率 |
| 来源权威性 | 30% | T1（官方一手）→ T5（匿名/UGC）五级分类 |
| 平台曝光量 | 15% | 跨平台传播广度 |
| 目标对齐度 | 25% | 与云市场竞争情报目标的相关程度 |
| 信息价值 | 15% | 是否包含独家数据、战略信号等高价值内容 |

**用户反馈机制：**
- **Highlight（标记重要）** — 9 种正向归因：数据口径好、战略信号强、适合引用等
- **Delete（标记无价值）** — 9 种负向归因：信息不真实、过时、无分析价值等
- 反馈自动驱动打分权重调整，支持来源黑白名单自动维护

## 🛠 技术栈

| 层级 | 技术 |
|------|------|
| 前端 | Next.js 16 + TypeScript + Tailwind CSS + Chart.js |
| 后端 | Python + FastAPI + Uvicorn |
| 数据库 | SQLite (本地) / Supabase PostgreSQL (部署) |
| Skill 引擎 | Python 标准库（零外部依赖） |
| 部署方案 | Vercel (前端+API) + Supabase (数据库) |
| 定时任务 | WorkBuddy Automation（每日 9:00 自动更新） |

## 📁 项目结构

```
Cloud_Intel/
├── README.md                           # 本文件
├── index.html                          # 静态版看板（独立可用）
├── backend/                            # FastAPI 后端
│   ├── requirements.txt
│   └── app/
│       ├── main.py                     # 应用入口
│       ├── database.py                 # 数据库管理（SQLite）
│       ├── models.py                   # Pydantic 数据模型
│       ├── seed_data.py                # 种子数据
│       ├── engines/
│       │   └── pipeline.py             # 清洗 → 打分 → 反馈 三引擎集成
│       └── routers/
│           ├── news.py                 # 资讯管理 API
│           ├── feedback.py             # 反馈系统 API
│           └── dashboard.py            # 仪表盘/时间轴/策略 API
├── frontend/cloud-intel/               # Next.js 前端
│   ├── src/
│   │   ├── app/
│   │   │   ├── page.tsx                # 主页面（六大模块）
│   │   │   ├── layout.tsx              # 根布局
│   │   │   └── globals.css             # 全局样式
│   │   ├── components/
│   │   │   └── DataComparison.tsx      # 数据对比图表组件
│   │   └── lib/
│   │       └── api.ts                  # API 服务层
│   └── next.config.ts                  # Next.js 配置（含 API 代理）
└── info-source-scoring/                # 信息清洗打分 Skill
    ├── SKILL.md                        # Skill 定义文件
    ├── scripts/
    │   ├── cleanse_engine.py           # 清洗引擎
    │   ├── score_engine.py             # 打分引擎
    │   └── feedback_engine.py          # 反馈学习引擎
    └── references/
        ├── data_schema.md              # 数据格式规范
        └── authority_tiers.md          # T1-T5 来源权威性分级
```

## 🚀 快速启动

### 前置要求
- Python 3.9+
- Node.js 18+
- npm 或 yarn

### 1. 启动后端

```bash
cd backend
pip install -r requirements.txt
python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

后端启动后可访问 API 文档：http://localhost:8000/docs

### 2. 启动前端

```bash
cd frontend/cloud-intel
npm install
npm run dev
```

前端默认运行在：http://localhost:3000

### 3. 打开浏览器

访问 **http://localhost:3000** 即可使用完整看板。

## 📡 API 端点

| 方法 | 路径 | 说明 |
|------|------|------|
| `GET` | `/api/news` | 获取已打分排序的资讯列表 |
| `POST` | `/api/news/ingest` | 接收原始资讯（自动清洗+打分） |
| `POST` | `/api/feedback` | 提交用户反馈（highlight/delete） |
| `GET` | `/api/feedback/stats` | 反馈统计数据 |
| `GET` | `/api/feedback/weights` | 当前评分权重配置 |
| `GET` | `/api/dashboard/stats` | 仪表盘统计概览 |
| `GET` | `/api/timeline` | 重要发声时间轴 |
| `GET` | `/api/strategies` | 策略建议 |
| `GET` | `/api/market-data` | 市场份额数据 |

## 🎯 适用场景

- **市场中台**：日常竞品监控，快速获取各云厂商最新动态
- **大会筹备**：整合营销前的竞品发声梳理，寻找差异化发声点
- **策略制定**：基于数据和趋势，辅助制定市场竞争策略
- **团队协作**：统一信息口径，避免重复调研

## 📝 使用说明

### 信息反馈
每条资讯右侧有反馈按钮，鼠标悬停即可看到：
- ✅ **Highlight** — 标记为有价值信息，系统会学习你的偏好
- ❌ **Delete** — 标记为低价值信息，并选择具体归因

你的每一次反馈都会优化后续的信息推荐质量。

### 数据口径
所有数据图表均标注来源（如 IDC、Gartner、Omdia、沙利文等），确保数据可溯源、可引用。

## ☁️ 部署到 Vercel + Supabase

本项目支持一键部署到 Vercel，使用 Supabase 作为云端数据库。

### 第一步：创建 Supabase 项目

1. 访问 [supabase.com](https://supabase.com)，创建一个新项目
2. 进入 **SQL Editor**，依次执行以下两个迁移文件：
   - `supabase/migrations/001_init.sql` — 创建表结构
   - `supabase/migrations/002_seed_data.sql` — 注入种子数据
3. 进入 **Settings → API**，记录以下信息：
   - `Project URL` → 对应 `NEXT_PUBLIC_SUPABASE_URL`
   - `anon public key` → 对应 `NEXT_PUBLIC_SUPABASE_ANON_KEY`
   - `service_role key` → 对应 `SUPABASE_SERVICE_ROLE_KEY`（可选）

### 第二步：部署到 Vercel

1. 将项目推送到 GitHub（已完成）
2. 访问 [vercel.com](https://vercel.com)，导入 GitHub 仓库
3. 设置 **Root Directory** 为 `frontend/cloud-intel`
4. 在 **Environment Variables** 中添加：

| 变量名 | 值 |
|--------|-----|
| `NEXT_PUBLIC_SUPABASE_URL` | 你的 Supabase Project URL |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | 你的 Supabase anon key |
| `SUPABASE_SERVICE_ROLE_KEY` | 你的 Supabase service role key（可选） |

5. 点击 **Deploy** 即可

### 第三步：验证

部署完成后，访问 Vercel 提供的 URL，你将看到完整的智能云市场情报看板。

> **注意**：本地开发仍可使用 FastAPI + SQLite 模式。设置环境变量 `USE_FASTAPI_BACKEND=true` 即可将 API 请求代理到本地 FastAPI 后端。

## 🤝 致谢

本项目使用 [WorkBuddy](https://www.codebuddy.cn/docs/workbuddy/Overview) 的 Skill 引擎和 Automation 能力构建。

---

*Built with ❤️ for cloud market intelligence.*
