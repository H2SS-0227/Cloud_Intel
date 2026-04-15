-- Cloud Intel - Supabase 数据库初始化脚本
-- 将 SQLite 表结构迁移到 PostgreSQL

-- 原始资讯表
CREATE TABLE IF NOT EXISTS raw_news (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    content TEXT DEFAULT '',
    source_name TEXT DEFAULT '',
    source_type TEXT DEFAULT '',
    source_url TEXT DEFAULT '',
    publish_date TEXT,
    crawl_date TIMESTAMPTZ DEFAULT NOW(),
    mentioned_vendors JSONB DEFAULT '[]',
    content_type TEXT DEFAULT '',
    is_primary_source BOOLEAN DEFAULT FALSE,
    is_verified BOOLEAN DEFAULT FALSE,
    search_index_count INTEGER DEFAULT 0,
    keyword_heat REAL DEFAULT 0,
    search_engine_coverage REAL DEFAULT 0,
    platform_count INTEGER DEFAULT 1,
    social_interactions INTEGER DEFAULT 0,
    spread_speed_24h INTEGER DEFAULT 0,
    keyword_relevance REAL DEFAULT 0,
    is_exclusive BOOLEAN DEFAULT FALSE,
    is_first_report BOOLEAN DEFAULT FALSE,
    has_quantitative_data BOOLEAN DEFAULT FALSE,
    has_clear_conclusion BOOLEAN DEFAULT FALSE,
    content_length INTEGER DEFAULT 0,
    tags JSONB DEFAULT '[]',
    raw_json JSONB DEFAULT '{}'
);

-- 清洗后资讯表
CREATE TABLE IF NOT EXISTS cleaned_news (
    id TEXT PRIMARY KEY,
    raw_id TEXT REFERENCES raw_news(id),
    title TEXT NOT NULL,
    content TEXT DEFAULT '',
    source_name TEXT DEFAULT '',
    source_type TEXT DEFAULT '',
    source_url TEXT DEFAULT '',
    publish_date TEXT,
    mentioned_vendors JSONB DEFAULT '[]',
    content_type TEXT DEFAULT '',
    is_valid BOOLEAN DEFAULT TRUE,
    validation_issues JSONB DEFAULT '[]',
    cross_validation_count INTEGER DEFAULT 1,
    cross_validation_sources JSONB DEFAULT '[]',
    cross_validation_reliable BOOLEAN DEFAULT FALSE,
    has_quantitative_data BOOLEAN DEFAULT FALSE,
    has_clear_conclusion BOOLEAN DEFAULT FALSE,
    content_length INTEGER DEFAULT 0,
    cleaned_at TIMESTAMPTZ DEFAULT NOW()
);

-- 打分结果表
CREATE TABLE IF NOT EXISTS scored_news (
    id SERIAL PRIMARY KEY,
    news_id TEXT NOT NULL REFERENCES cleaned_news(id),
    rank_position INTEGER,
    composite_score REAL NOT NULL,
    confidence_level TEXT,
    geo_frequency_score REAL DEFAULT 0,
    source_authority_score REAL DEFAULT 0,
    platform_exposure_score REAL DEFAULT 0,
    target_alignment_score REAL DEFAULT 0,
    info_value_score REAL DEFAULT 0,
    cross_validated BOOLEAN DEFAULT FALSE,
    scored_at TIMESTAMPTZ DEFAULT NOW(),
    weights_snapshot JSONB DEFAULT '{}'
);

-- 用户反馈表
CREATE TABLE IF NOT EXISTS user_feedback (
    id TEXT PRIMARY KEY,
    news_id TEXT NOT NULL,
    action TEXT NOT NULL CHECK(action IN ('highlight', 'delete')),
    reason TEXT DEFAULT '',
    dimension_scores JSONB DEFAULT '{}',
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- 权重配置表
CREATE TABLE IF NOT EXISTS scoring_weights (
    id SERIAL PRIMARY KEY,
    geo_frequency REAL DEFAULT 0.15,
    source_authority REAL DEFAULT 0.30,
    platform_exposure REAL DEFAULT 0.15,
    target_alignment REAL DEFAULT 0.25,
    info_value REAL DEFAULT 0.15,
    is_active BOOLEAN DEFAULT TRUE,
    confidence REAL DEFAULT 0,
    adjustment_reason TEXT DEFAULT '',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- 来源黑白名单表
CREATE TABLE IF NOT EXISTS source_lists (
    id SERIAL PRIMARY KEY,
    source_name TEXT NOT NULL,
    list_type TEXT NOT NULL CHECK(list_type IN ('blacklist', 'whitelist')),
    reason TEXT DEFAULT '',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(source_name, list_type)
);

-- 时间轴事件表
CREATE TABLE IF NOT EXISTS timeline_events (
    id TEXT PRIMARY KEY,
    date TEXT NOT NULL,
    vendor TEXT NOT NULL,
    event_type TEXT DEFAULT '',
    importance TEXT DEFAULT 'normal',
    title TEXT NOT NULL,
    description TEXT DEFAULT '',
    source TEXT DEFAULT '',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- 策略建议表
CREATE TABLE IF NOT EXISTS strategies (
    id SERIAL PRIMARY KEY,
    priority TEXT DEFAULT 'medium',
    title TEXT NOT NULL,
    items JSONB DEFAULT '[]',
    category TEXT DEFAULT '',
    generated_at TIMESTAMPTZ DEFAULT NOW(),
    is_active BOOLEAN DEFAULT TRUE
);

-- 系统配置表
CREATE TABLE IF NOT EXISTS system_config (
    key TEXT PRIMARY KEY,
    value TEXT DEFAULT '',
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- 创建索引
CREATE INDEX IF NOT EXISTS idx_raw_news_date ON raw_news(publish_date);
CREATE INDEX IF NOT EXISTS idx_cleaned_news_date ON cleaned_news(publish_date);
CREATE INDEX IF NOT EXISTS idx_scored_news_score ON scored_news(composite_score DESC);
CREATE INDEX IF NOT EXISTS idx_feedback_news ON user_feedback(news_id);
CREATE INDEX IF NOT EXISTS idx_timeline_date ON timeline_events(date DESC);
CREATE INDEX IF NOT EXISTS idx_cleaned_news_valid ON cleaned_news(is_valid);
CREATE INDEX IF NOT EXISTS idx_scoring_weights_active ON scoring_weights(is_active);

-- 插入默认权重
INSERT INTO scoring_weights (geo_frequency, source_authority, platform_exposure, target_alignment, info_value, is_active, adjustment_reason)
VALUES (0.15, 0.30, 0.15, 0.25, 0.15, TRUE, '系统默认权重')
ON CONFLICT DO NOTHING;

-- 启用 RLS（行级安全，可选）
ALTER TABLE raw_news ENABLE ROW LEVEL SECURITY;
ALTER TABLE cleaned_news ENABLE ROW LEVEL SECURITY;
ALTER TABLE scored_news ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_feedback ENABLE ROW LEVEL SECURITY;
ALTER TABLE scoring_weights ENABLE ROW LEVEL SECURITY;
ALTER TABLE source_lists ENABLE ROW LEVEL SECURITY;
ALTER TABLE timeline_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE strategies ENABLE ROW LEVEL SECURITY;
ALTER TABLE system_config ENABLE ROW LEVEL SECURITY;

-- 允许匿名读写（简化版，生产环境应配置更严格的策略）
CREATE POLICY "Allow all" ON raw_news FOR ALL USING (true) WITH CHECK (true);
CREATE POLICY "Allow all" ON cleaned_news FOR ALL USING (true) WITH CHECK (true);
CREATE POLICY "Allow all" ON scored_news FOR ALL USING (true) WITH CHECK (true);
CREATE POLICY "Allow all" ON user_feedback FOR ALL USING (true) WITH CHECK (true);
CREATE POLICY "Allow all" ON scoring_weights FOR ALL USING (true) WITH CHECK (true);
CREATE POLICY "Allow all" ON source_lists FOR ALL USING (true) WITH CHECK (true);
CREATE POLICY "Allow all" ON timeline_events FOR ALL USING (true) WITH CHECK (true);
CREATE POLICY "Allow all" ON strategies FOR ALL USING (true) WITH CHECK (true);
CREATE POLICY "Allow all" ON system_config FOR ALL USING (true) WITH CHECK (true);
