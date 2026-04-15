-- ============================================
-- Cloud Intel - Supabase 一键初始化脚本
-- 在 Supabase SQL Editor 中全选复制粘贴执行即可
-- ============================================

-- ============ 第一部分：创建表 ============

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

CREATE TABLE IF NOT EXISTS user_feedback (
    id TEXT PRIMARY KEY,
    news_id TEXT NOT NULL,
    action TEXT NOT NULL CHECK(action IN ('highlight', 'delete')),
    reason TEXT DEFAULT '',
    dimension_scores JSONB DEFAULT '{}',
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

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

CREATE TABLE IF NOT EXISTS source_lists (
    id SERIAL PRIMARY KEY,
    source_name TEXT NOT NULL,
    list_type TEXT NOT NULL CHECK(list_type IN ('blacklist', 'whitelist')),
    reason TEXT DEFAULT '',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(source_name, list_type)
);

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

CREATE TABLE IF NOT EXISTS strategies (
    id SERIAL PRIMARY KEY,
    priority TEXT DEFAULT 'medium',
    title TEXT NOT NULL,
    items JSONB DEFAULT '[]',
    category TEXT DEFAULT '',
    generated_at TIMESTAMPTZ DEFAULT NOW(),
    is_active BOOLEAN DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS system_config (
    key TEXT PRIMARY KEY,
    value TEXT DEFAULT '',
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============ 第二部分：索引 ============

CREATE INDEX IF NOT EXISTS idx_raw_news_date ON raw_news(publish_date);
CREATE INDEX IF NOT EXISTS idx_cleaned_news_date ON cleaned_news(publish_date);
CREATE INDEX IF NOT EXISTS idx_scored_news_score ON scored_news(composite_score DESC);
CREATE INDEX IF NOT EXISTS idx_feedback_news ON user_feedback(news_id);
CREATE INDEX IF NOT EXISTS idx_timeline_date ON timeline_events(date DESC);
CREATE INDEX IF NOT EXISTS idx_cleaned_news_valid ON cleaned_news(is_valid);
CREATE INDEX IF NOT EXISTS idx_scoring_weights_active ON scoring_weights(is_active);

-- ============ 第三部分：默认权重 ============

INSERT INTO scoring_weights (geo_frequency, source_authority, platform_exposure, target_alignment, info_value, is_active, adjustment_reason)
VALUES (0.15, 0.30, 0.15, 0.25, 0.15, TRUE, '系统默认权重')
ON CONFLICT DO NOTHING;

-- ============ 第四部分：RLS 策略 ============

ALTER TABLE raw_news ENABLE ROW LEVEL SECURITY;
ALTER TABLE cleaned_news ENABLE ROW LEVEL SECURITY;
ALTER TABLE scored_news ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_feedback ENABLE ROW LEVEL SECURITY;
ALTER TABLE scoring_weights ENABLE ROW LEVEL SECURITY;
ALTER TABLE source_lists ENABLE ROW LEVEL SECURITY;
ALTER TABLE timeline_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE strategies ENABLE ROW LEVEL SECURITY;
ALTER TABLE system_config ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Allow all" ON raw_news FOR ALL USING (true) WITH CHECK (true);
CREATE POLICY "Allow all" ON cleaned_news FOR ALL USING (true) WITH CHECK (true);
CREATE POLICY "Allow all" ON scored_news FOR ALL USING (true) WITH CHECK (true);
CREATE POLICY "Allow all" ON user_feedback FOR ALL USING (true) WITH CHECK (true);
CREATE POLICY "Allow all" ON scoring_weights FOR ALL USING (true) WITH CHECK (true);
CREATE POLICY "Allow all" ON source_lists FOR ALL USING (true) WITH CHECK (true);
CREATE POLICY "Allow all" ON timeline_events FOR ALL USING (true) WITH CHECK (true);
CREATE POLICY "Allow all" ON strategies FOR ALL USING (true) WITH CHECK (true);
CREATE POLICY "Allow all" ON system_config FOR ALL USING (true) WITH CHECK (true);

-- ============ 第五部分：种子数据 ============

INSERT INTO raw_news (id, title, content, source_name, source_type, publish_date, mentioned_vendors, content_type, is_primary_source, is_verified, search_index_count, keyword_heat, search_engine_coverage, platform_count, social_interactions, spread_speed_24h, keyword_relevance, has_quantitative_data, has_clear_conclusion, content_length, tags)
VALUES
('news_20260409_001', '阿里百度腾讯集体加入AI算力涨价潮，云计算终结近20年降价史', '4月9日腾讯云宣布自5月9日起对AI算力、容器服务TKE、弹性MapReduce等产品统一上调5%。此前阿里云涨幅5%-34%、百度智能云5%-30%，标志着云计算行业近20年只降不升周期正式终结。', '界面新闻', '财经媒体', '2026-04-09T09:00:00+08:00', '["阿里云","百度智能云","腾讯云"]', '价格调整', FALSE, FALSE, 85, 88, 0.9, 8, 15200, 35, 0.95, TRUE, TRUE, 130, '["涨价","AI算力","行业变局"]'),
('news_20260410_001', '阿里云一周连推三款Qwen模型：通用推理、端侧部署、200万Token长文档', '阿里在4月第一周连续发布Qwen-Max新一代、多模态轻量版、长文档处理模型（上下文200万Token），API定价大幅下降。', 'CSDN', '技术媒体', '2026-04-10T10:00:00+08:00', '["阿里云"]', '产品发布', FALSE, FALSE, 72, 82, 0.85, 6, 8900, 22, 0.88, TRUE, TRUE, 120, '["Qwen","大模型","产品发布"]'),
('news_20260402_001', '豆包大模型日均Token使用量突破120万亿，三个月翻番', '4月2日火山引擎AI创新巡展武汉站披露，豆包大模型日均Token使用量已从60万亿飙升至120万亿。', '36氪', '科技媒体', '2026-04-02T14:00:00+08:00', '["火山引擎"]', '技术突破', FALSE, FALSE, 65, 85, 0.8, 5, 12000, 28, 0.90, TRUE, TRUE, 110, '["豆包","Token","火山引擎"]'),
('news_20260409_002', 'AWS AI服务年化营收突破150亿美元，CEO首次公开AI营收数据', '4月9日Amazon CEO Andy Jassy首度公布AWS AI服务Q1年化营收突破150亿美元。', 'Amazon Press', '官方新闻稿', '2026-04-09T08:00:00+08:00', '["AWS"]', '财报数据', TRUE, FALSE, 120, 90, 0.95, 10, 25000, 45, 0.85, TRUE, TRUE, 115, '["AWS","财报","AI营收"]'),
('news_20260411_001', '火山引擎发布豆包语音模型创业者加速计划', '火山引擎正式发布面向初创企业的语音模型加速计划，提供语音合成、声音复刻和语音识别等大模型资源支持。', '新浪AI', '科技媒体', '2026-04-11T11:00:00+08:00', '["火山引擎"]', '生态合作', FALSE, FALSE, 38, 68, 0.65, 4, 5600, 12, 0.80, TRUE, FALSE, 95, '["语音模型","豆包"]'),
('news_20260413_001', '腾讯云混元3.0定档4月发布，深度整合微信生态', '腾讯新一代大模型混元3.0正在内部测试，计划4月推出。不做最强模型做最好用的模型。', '财新周刊', '财经媒体', '2026-04-13T09:00:00+08:00', '["腾讯云"]', '产品发布', FALSE, FALSE, 60, 78, 0.8, 7, 18000, 30, 0.92, FALSE, TRUE, 120, '["混元3.0","腾讯云","微信生态"]'),
('news_20260402_002', '微软发布三款MAI自研AI模型，首次挑战OpenAI和Google', '4月2日微软在MAI品牌下发布三款自研模型。', 'Tech Insider', '科技媒体', '2026-04-02T16:00:00+08:00', '["Azure"]', '产品发布', FALSE, FALSE, 95, 86, 0.9, 9, 20000, 40, 0.82, TRUE, TRUE, 125, '["微软","MAI","自研模型"]'),
('news_20260414_001', 'Google发布Gemini 3重大更新，扩展多模态能力并深度集成Workspace', '4月中旬Google宣布Gemini 3 AI模型重大更新。', 'Google Blog', '官方博客', '2026-04-14T10:00:00+08:00', '["Google Cloud"]', '产品发布', TRUE, FALSE, 150, 92, 0.95, 12, 30000, 50, 0.86, TRUE, TRUE, 120, '["Gemini 3","Google","多模态"]'),
('news_20260415_001', '阿里云AI算力产品4月18日起涨价5%-34%', '3月18日阿里云公告4月18日起调价。', '阿里云官网', '云厂商官网', '2026-04-15T08:00:00+08:00', '["阿里云"]', '价格调整', TRUE, TRUE, 55, 75, 0.75, 6, 8000, 18, 0.88, TRUE, TRUE, 95, '["涨价","阿里云","算力"]'),
('news_20260413_002', '华为云盘古大模型全尺寸开源，INSPIRE创想者大会6月举办', '华为云CEO宣布盘古大模型已实现全尺寸开源。', 'CSDN', '技术媒体', '2026-04-13T14:00:00+08:00', '["华为云"]', '技术突破', FALSE, FALSE, 48, 72, 0.7, 5, 6800, 15, 0.82, FALSE, TRUE, 90, '["盘古","开源","华为云"]'),
('news_20260412_001', '百度文心大模型5.0商业化加速，ERNIE-4.5-VL开源', '文心大模型5.0持续商业化推进。百度智能云同步开源ERNIE-4.5-VL-28B多模态模型。', '百度智能云', '云厂商官网', '2026-04-12T10:00:00+08:00', '["百度智能云"]', '产品发布', TRUE, FALSE, 35, 65, 0.6, 4, 4500, 10, 0.80, TRUE, FALSE, 95, '["文心","ERNIE","开源"]')
ON CONFLICT (id) DO NOTHING;

INSERT INTO cleaned_news (id, raw_id, title, content, source_name, source_type, source_url, publish_date, mentioned_vendors, content_type, is_valid, cross_validation_count, has_quantitative_data, has_clear_conclusion, content_length)
SELECT id, id, title, content, source_name, source_type, source_url, publish_date, mentioned_vendors, content_type, TRUE, 1, has_quantitative_data, has_clear_conclusion, content_length
FROM raw_news
ON CONFLICT (id) DO NOTHING;

INSERT INTO timeline_events (id, date, vendor, event_type, importance, title, description, source)
VALUES
('evt_20260414_001', '2026-04-14', 'google', '产品升级', 'critical', 'Gemini 3重大更新发布', 'Google发布Gemini 3重大更新，增强多模态推理和视频理解。', 'Google Blog'),
('evt_20260413_001', '2026-04-13', 'tencent', '产品发布', 'critical', '混元3.0定档4月发布', '腾讯混元3.0定档4月推出，深度整合微信生态。', '财新周刊'),
('evt_20260413_002', '2026-04-13', 'huawei', '大会预告', 'important', '华为云INSPIRE创想者大会定档6月', '华为云INSPIRE创想者大会定档6月4-5日上海。', '华为云'),
('evt_20260410_001', '2026-04-10', 'alicloud', '产品发布', 'critical', '阿里一周连推三款Qwen模型', '阿里密集发布Qwen-Max新一代、多模态轻量版、长文档处理模型。', 'CSDN'),
('evt_20260409_001', '2026-04-09', 'tencent', '价格调整', 'critical', '云计算行业集体涨价终结20年降价史', '腾讯云涨5%，阿里云5%-34%，百度云5%-30%。', '界面新闻'),
('evt_20260409_002', '2026-04-09', 'aws', '财报披露', 'critical', 'AWS AI营收年化突破$150亿', 'Amazon CEO首度公布AWS AI服务年化营收突破$150亿。', 'Amazon Press'),
('evt_20260402_001', '2026-04-02', 'volcengine', '数据里程碑', 'critical', '豆包日均Token突破120万亿', '豆包大模型日均Token从60万亿飙升至120万亿。', '36氪'),
('evt_20260402_002', '2026-04-02', 'azure', '产品发布', 'critical', '微软发布三款MAI自研模型', '微软MAI品牌下发布三款自研模型。', 'Microsoft Blog'),
('evt_20260320_001', '2026-03-20', 'huawei', '开源战略', 'critical', '盘古大模型全尺寸开源', '华为云CEO宣布盘古大模型全尺寸开源。', 'CSDN')
ON CONFLICT (id) DO NOTHING;

INSERT INTO strategies (priority, title, items, category)
VALUES
('high', '应对行业集体涨价潮：温和策略+价值锚定', '["当前云计算行业近20年首次集体涨价，腾讯云5%涨幅为行业最温和","建议将涨幅最小转化为营销优势","推出AI效果保障计划","针对中小企业推出算力补贴专项扶持"]', '价格策略'),
('high', '混元3.0发布窗口：差异化定位+生态护城河', '["主打生态整合最深而非性能最强","重点展示微信生态集成案例","针对阿里200万Token长文档发布混元企业级文档处理方案","建议同步发布企业AI数据安全白皮书"]', '产品策略'),
('high', '应对火山引擎Token量暴增：开发者生态反攻', '["火山引擎日均Token三个月翻番至120万亿，需紧急应对","推出混元开发者免费额度加倍计划","加速腾讯云AI代码助手推广","联合微信小程序社区推出AI+小程序创新大赛"]', '生态策略'),
('medium', '关键时间节点发声规划（4-6月）', '["4月中下旬：混元3.0正式发布","5月上旬：腾讯Q1财报季主动释放AI增长数据","5月9日涨价生效前推出老客户锁价计划","6月：针对华为INSPIRE大会提前策划技术开放日"]', '传播策略');

INSERT INTO system_config (key, value)
VALUES ('current_positioning', '{"title":"腾讯云当前核心发声口径","points":["不做最强模型，做最好用的模型","安全可信的私有化部署","温和涨价，品质为先","生态整合最深"]}')
ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value;
