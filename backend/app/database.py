"""
SQLite 数据库管理模块
负责数据库初始化、连接管理和表结构创建
"""
import aiosqlite
import os
import json
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "cloud_intel.db")


async def get_db():
    """获取数据库连接"""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    db = await aiosqlite.connect(DB_PATH)
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA journal_mode=WAL")
    await db.execute("PRAGMA foreign_keys=ON")
    try:
        yield db
    finally:
        await db.close()


async def init_db():
    """初始化数据库表结构"""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("PRAGMA journal_mode=WAL")
        await db.execute("PRAGMA foreign_keys=ON")

        # 原始资讯表
        await db.execute("""
            CREATE TABLE IF NOT EXISTS raw_news (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                content TEXT DEFAULT '',
                source_name TEXT DEFAULT '',
                source_type TEXT DEFAULT '',
                source_url TEXT DEFAULT '',
                publish_date TEXT,
                crawl_date TEXT DEFAULT (datetime('now')),
                mentioned_vendors TEXT DEFAULT '[]',
                content_type TEXT DEFAULT '',
                is_primary_source INTEGER DEFAULT 0,
                is_verified INTEGER DEFAULT 0,
                search_index_count INTEGER DEFAULT 0,
                keyword_heat REAL DEFAULT 0,
                search_engine_coverage REAL DEFAULT 0,
                platform_count INTEGER DEFAULT 1,
                social_interactions INTEGER DEFAULT 0,
                spread_speed_24h INTEGER DEFAULT 0,
                keyword_relevance REAL DEFAULT 0,
                is_exclusive INTEGER DEFAULT 0,
                is_first_report INTEGER DEFAULT 0,
                has_quantitative_data INTEGER DEFAULT 0,
                has_clear_conclusion INTEGER DEFAULT 0,
                content_length INTEGER DEFAULT 0,
                tags TEXT DEFAULT '[]',
                raw_json TEXT DEFAULT '{}'
            )
        """)

        # 清洗后资讯表
        await db.execute("""
            CREATE TABLE IF NOT EXISTS cleaned_news (
                id TEXT PRIMARY KEY,
                raw_id TEXT REFERENCES raw_news(id),
                title TEXT NOT NULL,
                content TEXT DEFAULT '',
                source_name TEXT DEFAULT '',
                source_type TEXT DEFAULT '',
                source_url TEXT DEFAULT '',
                publish_date TEXT,
                mentioned_vendors TEXT DEFAULT '[]',
                content_type TEXT DEFAULT '',
                is_valid INTEGER DEFAULT 1,
                validation_issues TEXT DEFAULT '[]',
                cross_validation_count INTEGER DEFAULT 1,
                cross_validation_sources TEXT DEFAULT '[]',
                cross_validation_reliable INTEGER DEFAULT 0,
                has_quantitative_data INTEGER DEFAULT 0,
                has_clear_conclusion INTEGER DEFAULT 0,
                content_length INTEGER DEFAULT 0,
                cleaned_at TEXT DEFAULT (datetime('now'))
            )
        """)

        # 打分结果表
        await db.execute("""
            CREATE TABLE IF NOT EXISTS scored_news (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                news_id TEXT NOT NULL REFERENCES cleaned_news(id),
                rank_position INTEGER,
                composite_score REAL NOT NULL,
                confidence_level TEXT,
                geo_frequency_score REAL DEFAULT 0,
                source_authority_score REAL DEFAULT 0,
                platform_exposure_score REAL DEFAULT 0,
                target_alignment_score REAL DEFAULT 0,
                info_value_score REAL DEFAULT 0,
                cross_validated INTEGER DEFAULT 0,
                scored_at TEXT DEFAULT (datetime('now')),
                weights_snapshot TEXT DEFAULT '{}'
            )
        """)

        # 用户反馈表
        await db.execute("""
            CREATE TABLE IF NOT EXISTS user_feedback (
                id TEXT PRIMARY KEY,
                news_id TEXT NOT NULL,
                action TEXT NOT NULL CHECK(action IN ('highlight', 'delete')),
                reason TEXT DEFAULT '',
                dimension_scores TEXT DEFAULT '{}',
                metadata TEXT DEFAULT '{}',
                created_at TEXT DEFAULT (datetime('now'))
            )
        """)

        # 权重配置表
        await db.execute("""
            CREATE TABLE IF NOT EXISTS scoring_weights (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                geo_frequency REAL DEFAULT 0.15,
                source_authority REAL DEFAULT 0.30,
                platform_exposure REAL DEFAULT 0.15,
                target_alignment REAL DEFAULT 0.25,
                info_value REAL DEFAULT 0.15,
                is_active INTEGER DEFAULT 1,
                confidence REAL DEFAULT 0,
                adjustment_reason TEXT DEFAULT '',
                created_at TEXT DEFAULT (datetime('now'))
            )
        """)

        # 来源黑白名单表
        await db.execute("""
            CREATE TABLE IF NOT EXISTS source_lists (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_name TEXT NOT NULL,
                list_type TEXT NOT NULL CHECK(list_type IN ('blacklist', 'whitelist')),
                reason TEXT DEFAULT '',
                created_at TEXT DEFAULT (datetime('now')),
                UNIQUE(source_name, list_type)
            )
        """)

        # 时间轴事件表
        await db.execute("""
            CREATE TABLE IF NOT EXISTS timeline_events (
                id TEXT PRIMARY KEY,
                date TEXT NOT NULL,
                vendor TEXT NOT NULL,
                event_type TEXT DEFAULT '',
                importance TEXT DEFAULT 'normal',
                title TEXT NOT NULL,
                description TEXT DEFAULT '',
                source TEXT DEFAULT '',
                created_at TEXT DEFAULT (datetime('now'))
            )
        """)

        # 策略建议表
        await db.execute("""
            CREATE TABLE IF NOT EXISTS strategies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                priority TEXT DEFAULT 'medium',
                title TEXT NOT NULL,
                items TEXT DEFAULT '[]',
                category TEXT DEFAULT '',
                generated_at TEXT DEFAULT (datetime('now')),
                is_active INTEGER DEFAULT 1
            )
        """)

        # 系统配置表
        await db.execute("""
            CREATE TABLE IF NOT EXISTS system_config (
                key TEXT PRIMARY KEY,
                value TEXT DEFAULT '',
                updated_at TEXT DEFAULT (datetime('now'))
            )
        """)

        # 创建索引
        await db.execute("CREATE INDEX IF NOT EXISTS idx_raw_news_date ON raw_news(publish_date)")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_cleaned_news_date ON cleaned_news(publish_date)")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_scored_news_score ON scored_news(composite_score DESC)")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_feedback_news ON user_feedback(news_id)")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_timeline_date ON timeline_events(date DESC)")

        # 插入默认权重（如不存在）
        row = await db.execute("SELECT COUNT(*) as cnt FROM scoring_weights WHERE is_active = 1")
        count = (await row.fetchone())[0]
        if count == 0:
            await db.execute("""
                INSERT INTO scoring_weights (geo_frequency, source_authority, platform_exposure, target_alignment, info_value, is_active, adjustment_reason)
                VALUES (0.15, 0.30, 0.15, 0.25, 0.15, 1, '系统默认权重')
            """)

        await db.commit()
        print(f"[DB] 数据库初始化完成: {DB_PATH}")
