"""
资讯管理 API 路由
负责资讯的 CRUD + 清洗打分管线
"""
import json
import uuid
import time
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, Query, HTTPException
import aiosqlite

from ..database import get_db
from ..models import (
    NewsItemCreate, NewsItemResponse, ScoredNewsResponse,
    PipelineResult
)
from ..engines.pipeline import (
    cleanse_pipeline, score_and_rank, cleanse_item, score_single_item, DEFAULT_WEIGHTS
)

router = APIRouter(prefix="/api/news", tags=["news"])


@router.get("", response_model=list[ScoredNewsResponse])
async def get_news(
    vendor: Optional[str] = Query(None, description="按厂商筛选"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: aiosqlite.Connection = Depends(get_db)
):
    """获取已打分排序的资讯列表"""
    query = """
        SELECT c.id, c.title, c.content, c.source_name, c.source_url, c.publish_date,
               c.mentioned_vendors, c.content_type, c.has_quantitative_data,
               c.has_clear_conclusion, c.content_length, c.cross_validation_count,
               s.composite_score, s.confidence_level, s.rank_position,
               s.geo_frequency_score, s.source_authority_score, s.platform_exposure_score,
               s.target_alignment_score, s.info_value_score, s.cross_validated,
               (SELECT uf.action FROM user_feedback uf WHERE uf.news_id = c.id ORDER BY uf.created_at DESC LIMIT 1) as user_action
        FROM cleaned_news c
        LEFT JOIN scored_news s ON s.news_id = c.id
        WHERE c.is_valid = 1
    """
    params = []

    if vendor:
        query += " AND c.mentioned_vendors LIKE ?"
        params.append(f"%{vendor}%")

    query += " ORDER BY COALESCE(s.composite_score, 0) DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])

    cursor = await db.execute(query, params)
    rows = await cursor.fetchall()

    results = []
    for row in rows:
        vendors = json.loads(row[6]) if row[6] else []
        dim_scores = {
            "geo_frequency": row[15] or 0,
            "source_authority": row[16] or 0,
            "platform_exposure": row[17] or 0,
            "target_alignment": row[18] or 0,
            "info_value": row[19] or 0,
        }
        results.append(ScoredNewsResponse(
            id=row[0], title=row[1], content=row[2] or "",
            source_name=row[3] or "", source_url=row[4] or "",
            publish_date=row[5] or "", mentioned_vendors=vendors,
            content_type=row[7] or "",
            has_quantitative_data=bool(row[8]),
            has_clear_conclusion=bool(row[9]),
            content_length=row[10] or 0,
            composite_score=row[12] or 0,
            confidence_level=row[13] or "",
            rank_position=row[14] or 0,
            dimension_scores=dim_scores,
            cross_validated=bool(row[20]),
            user_action=row[21],
        ))
    return results


@router.post("/ingest", response_model=PipelineResult)
async def ingest_news(
    items: list[NewsItemCreate],
    db: aiosqlite.Connection = Depends(get_db)
):
    """
    接收原始资讯 → 自动执行清洗 → 打分 → 入库
    完整的信息处理管线
    """
    start = time.time()

    # 1. 准备原始数据
    raw_items = []
    for item in items:
        item_id = item.id or f"item_{datetime.now().strftime('%Y%m%d%H%M%S')}_{uuid.uuid4().hex[:8]}"
        raw_dict = item.model_dump()
        raw_dict["id"] = item_id
        raw_items.append(raw_dict)

        # 存入 raw_news
        await db.execute("""
            INSERT OR REPLACE INTO raw_news (id, title, content, source_name, source_type, source_url,
                publish_date, mentioned_vendors, content_type, is_primary_source, is_verified,
                search_index_count, keyword_heat, search_engine_coverage, platform_count,
                social_interactions, spread_speed_24h, keyword_relevance, is_exclusive,
                is_first_report, has_quantitative_data, has_clear_conclusion, content_length, tags, raw_json)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            item_id, raw_dict["title"], raw_dict["content"], raw_dict["source_name"],
            raw_dict["source_type"], raw_dict["source_url"], raw_dict["publish_date"],
            json.dumps(raw_dict["mentioned_vendors"], ensure_ascii=False),
            raw_dict["content_type"], int(raw_dict["is_primary_source"]),
            int(raw_dict["is_verified"]), raw_dict["search_index_count"],
            raw_dict["keyword_heat"], raw_dict["search_engine_coverage"],
            raw_dict["platform_count"], raw_dict["social_interactions"],
            raw_dict["spread_speed_24h"], raw_dict["keyword_relevance"],
            int(raw_dict["is_exclusive"]), int(raw_dict["is_first_report"]),
            int(raw_dict["has_quantitative_data"]), int(raw_dict["has_clear_conclusion"]),
            len(raw_dict["content"]), json.dumps(raw_dict["tags"], ensure_ascii=False),
            json.dumps(raw_dict, ensure_ascii=False)
        ))

    # 2. 清洗
    result = cleanse_pipeline(raw_items)
    cleaned = result["cleaned_items"]

    # 3. 存入 cleaned_news
    for item in cleaned:
        await db.execute("""
            INSERT OR REPLACE INTO cleaned_news (id, raw_id, title, content, source_name, source_type,
                source_url, publish_date, mentioned_vendors, content_type, is_valid,
                validation_issues, cross_validation_count, has_quantitative_data,
                has_clear_conclusion, content_length)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            item.get("id", ""), item.get("id", ""), item["title"], item["content"],
            item["source_name"], item.get("source_type", ""),
            item.get("source_url", ""), item.get("publish_date", ""),
            json.dumps(item.get("mentioned_vendors", []), ensure_ascii=False),
            item.get("content_type", ""), int(item.get("is_valid", True)),
            json.dumps(item.get("validation_issues", []), ensure_ascii=False),
            item.get("cross_validation_count", 1),
            int(item.get("has_quantitative_data", False)),
            int(item.get("has_clear_conclusion", False)),
            item.get("content_length", 0)
        ))

    # 4. 获取当前权重
    cursor = await db.execute("SELECT * FROM scoring_weights WHERE is_active = 1 ORDER BY id DESC LIMIT 1")
    w_row = await cursor.fetchone()
    weights = DEFAULT_WEIGHTS
    if w_row:
        weights = {
            "geo_frequency": w_row[1],
            "source_authority": w_row[2],
            "platform_exposure": w_row[3],
            "target_alignment": w_row[4],
            "info_value": w_row[5],
        }

    # 5. 打分
    scored = score_and_rank(cleaned, weights)

    # 6. 存入 scored_news
    for s in scored:
        item = s["item"]
        ds = s["dimension_scores"]
        await db.execute("""
            INSERT OR REPLACE INTO scored_news (news_id, rank_position, composite_score,
                confidence_level, geo_frequency_score, source_authority_score,
                platform_exposure_score, target_alignment_score, info_value_score,
                cross_validated, weights_snapshot)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)
        """, (
            item.get("id", ""), s["rank"], s["composite_score"],
            s["confidence_level"], ds["geo_frequency"], ds["source_authority"],
            ds["platform_exposure"], ds["target_alignment"], ds["info_value"],
            int(s["cross_validated"]),
            json.dumps(weights, ensure_ascii=False)
        ))

    await db.commit()

    elapsed = (time.time() - start) * 1000
    avg_score = sum(s["composite_score"] for s in scored) / len(scored) if scored else 0
    hc = sum(1 for s in scored if s["composite_score"] >= 70)

    return PipelineResult(
        raw_count=len(raw_items),
        cleaned_count=len(cleaned),
        duplicate_count=result["stats"]["duplicate_count"],
        invalid_count=result["stats"]["invalid_count"],
        scored_count=len(scored),
        avg_score=round(avg_score, 2),
        high_confidence_count=hc,
        processing_time_ms=round(elapsed, 2)
    )


@router.get("/stats")
async def get_news_stats(db: aiosqlite.Connection = Depends(get_db)):
    """获取资讯统计数据"""
    total = (await (await db.execute("SELECT COUNT(*) FROM cleaned_news WHERE is_valid=1")).fetchone())[0]
    high_conf = (await (await db.execute(
        "SELECT COUNT(*) FROM scored_news WHERE composite_score >= 70"
    )).fetchone())[0]
    avg = (await (await db.execute(
        "SELECT AVG(composite_score) FROM scored_news"
    )).fetchone())[0] or 0

    return {
        "total_news": total,
        "high_confidence_count": high_conf,
        "avg_score": round(avg, 2),
    }
