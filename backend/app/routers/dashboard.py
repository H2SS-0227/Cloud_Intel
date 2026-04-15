"""
仪表盘、时间轴、策略 API 路由
"""
import json
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, Query
import aiosqlite

from ..database import get_db
from ..models import (
    DashboardStats, TimelineEventCreate, TimelineEventResponse,
    StrategyResponse, StrategyOverview, CurrentPositioning
)

router = APIRouter(prefix="/api", tags=["dashboard"])


# ==================== Dashboard ====================

@router.get("/dashboard/stats", response_model=DashboardStats)
async def get_dashboard_stats(db: aiosqlite.Connection = Depends(get_db)):
    """获取仪表盘统计数据"""
    total = (await (await db.execute("SELECT COUNT(*) FROM cleaned_news WHERE is_valid=1")).fetchone())[0]
    events = (await (await db.execute("SELECT COUNT(*) FROM timeline_events")).fetchone())[0]
    strategies = (await (await db.execute("SELECT COUNT(*) FROM strategies WHERE is_active=1")).fetchone())[0]
    avg = (await (await db.execute("SELECT AVG(composite_score) FROM scored_news")).fetchone())[0] or 0
    hc = (await (await db.execute("SELECT COUNT(*) FROM scored_news WHERE composite_score >= 70")).fetchone())[0]

    return DashboardStats(
        total_news=total,
        news_change=f"共 {total} 条已评分资讯",
        vendor_count=8,
        event_count=events,
        strategy_count=strategies,
        last_updated=datetime.now().isoformat(),
        high_confidence_count=hc,
        avg_score=round(avg, 2),
    )


# ==================== Timeline ====================

@router.get("/timeline", response_model=list[TimelineEventResponse])
async def get_timeline(
    vendor: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    db: aiosqlite.Connection = Depends(get_db)
):
    """获取时间轴事件"""
    query = "SELECT * FROM timeline_events"
    params = []
    if vendor:
        query += " WHERE vendor = ?"
        params.append(vendor)
    query += " ORDER BY date DESC LIMIT ?"
    params.append(limit)

    cursor = await db.execute(query, params)
    rows = await cursor.fetchall()
    return [
        TimelineEventResponse(
            id=r[0], date=r[1], vendor=r[2], event_type=r[3],
            importance=r[4], title=r[5], description=r[6],
            source=r[7], created_at=r[8] or ""
        ) for r in rows
    ]


@router.post("/timeline", response_model=TimelineEventResponse)
async def create_timeline_event(
    event: TimelineEventCreate,
    db: aiosqlite.Connection = Depends(get_db)
):
    """创建时间轴事件"""
    eid = event.id or f"evt_{datetime.now().strftime('%Y%m%d%H%M%S')}"
    await db.execute(
        "INSERT OR REPLACE INTO timeline_events (id, date, vendor, event_type, importance, title, description, source) "
        "VALUES (?,?,?,?,?,?,?,?)",
        (eid, event.date, event.vendor, event.event_type, event.importance,
         event.title, event.description, event.source)
    )
    await db.commit()
    return TimelineEventResponse(id=eid, **event.model_dump(exclude={"id"}), created_at=datetime.now().isoformat())


@router.post("/timeline/batch")
async def batch_create_timeline(
    events: list[TimelineEventCreate],
    db: aiosqlite.Connection = Depends(get_db)
):
    """批量创建时间轴事件"""
    created = []
    for event in events:
        eid = event.id or f"evt_{datetime.now().strftime('%Y%m%d%H%M%S')}_{len(created)}"
        await db.execute(
            "INSERT OR REPLACE INTO timeline_events (id, date, vendor, event_type, importance, title, description, source) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (eid, event.date, event.vendor, event.event_type, event.importance,
             event.title, event.description, event.source)
        )
        created.append(eid)
    await db.commit()
    return {"created": len(created), "ids": created}


# ==================== Strategies ====================

@router.get("/strategies", response_model=StrategyOverview)
async def get_strategies(db: aiosqlite.Connection = Depends(get_db)):
    """获取策略建议"""
    cursor = await db.execute("SELECT * FROM strategies WHERE is_active=1 ORDER BY id")
    rows = await cursor.fetchall()

    strategies = []
    for r in rows:
        items = json.loads(r[3]) if r[3] else []
        strategies.append(StrategyResponse(
            id=r[0], priority=r[1], title=r[2], items=items,
            category=r[4] or "", generated_at=r[5] or ""
        ))

    # 获取当前定位（存在 system_config 中）
    cursor = await db.execute("SELECT value FROM system_config WHERE key='current_positioning'")
    pos_row = await cursor.fetchone()
    positioning = CurrentPositioning(title="腾讯云当前核心发声口径", points=[])
    if pos_row and pos_row[0]:
        pos_data = json.loads(pos_row[0])
        positioning = CurrentPositioning(**pos_data)

    return StrategyOverview(current_positioning=positioning, strategies=strategies)


@router.post("/strategies/batch")
async def batch_create_strategies(
    strategies: list[dict],
    db: aiosqlite.Connection = Depends(get_db)
):
    """批量创建策略"""
    for s in strategies:
        await db.execute(
            "INSERT INTO strategies (priority, title, items, category) VALUES (?,?,?,?)",
            (s.get("priority", "medium"), s["title"],
             json.dumps(s.get("items", []), ensure_ascii=False),
             s.get("category", ""))
        )
    await db.commit()
    return {"created": len(strategies)}


@router.post("/config/positioning")
async def update_positioning(
    data: CurrentPositioning,
    db: aiosqlite.Connection = Depends(get_db)
):
    """更新当前定位"""
    await db.execute(
        "INSERT OR REPLACE INTO system_config (key, value) VALUES ('current_positioning', ?)",
        (json.dumps(data.model_dump(), ensure_ascii=False),)
    )
    await db.commit()
    return {"status": "ok"}


# ==================== Market Data ====================

@router.get("/market-data")
async def get_market_data():
    """返回市场数据（静态数据，可后续改为从DB读取）"""
    return {
        "iaas": {
            "labels": ["阿里云", "华为云", "腾讯云", "百度智能云", "AWS(中国)", "火山引擎"],
            "data": [32.8, 19.5, 15.8, 8.6, 6.2, 4.5],
            "source": "IDC 2025Q4 中国公有云IaaS市场追踪报告"
        },
        "saas": {
            "labels": ["阿里云", "腾讯云", "华为云", "百度智能云", "火山引擎", "金山云"],
            "data": [18.2, 14.6, 12.8, 9.5, 7.2, 5.1],
            "source": "IDC 2025Q4 中国SaaS市场追踪报告"
        },
        "global": {
            "labels": ["AWS", "Azure", "Google Cloud", "阿里云", "华为云", "腾讯云", "IBM Cloud", "Oracle Cloud"],
            "data": [31, 25, 12, 6, 3.5, 2.8, 2.5, 2.2],
            "source": "Synergy Research Group 2025Q4"
        },
        "token": {
            "labels": ["火山引擎(豆包)", "阿里云(通义)", "百度智能云(文心)", "腾讯云(混元)", "AWS(Bedrock)", "Azure(OpenAI)", "Google(Gemini)"],
            "data": [12000, 8500, 6200, 4800, 15000, 18000, 9500],
            "source": "各厂商公开数据及第三方监测, 2026Q1"
        }
    }


# ==================== Vendors ====================

@router.get("/vendors")
async def get_vendors():
    """获取厂商列表"""
    return [
        {"id": "alicloud", "name": "阿里云", "short": "阿里", "color": "#ff6a00", "icon": "🟠"},
        {"id": "volcengine", "name": "火山引擎", "short": "火山", "color": "#3b82f6", "icon": "🔵"},
        {"id": "baidu", "name": "百度智能云", "short": "百度", "color": "#2563eb", "icon": "🔷"},
        {"id": "tencent", "name": "腾讯云", "short": "腾讯", "color": "#06b6d4", "icon": "🟦"},
        {"id": "huawei", "name": "华为云", "short": "华为", "color": "#cf090b", "icon": "🔴"},
        {"id": "aws", "name": "Amazon AWS", "short": "AWS", "color": "#ff9900", "icon": "🟡"},
        {"id": "azure", "name": "Microsoft Azure", "short": "Azure", "color": "#0078d4", "icon": "💎"},
        {"id": "google", "name": "Google Cloud", "short": "GCP", "color": "#4285f4", "icon": "🌐"},
    ]
