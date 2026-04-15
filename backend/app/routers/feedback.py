"""
用户反馈 API 路由
处理 highlight/delete 反馈 + 权重动态调整
"""
import json
import uuid
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
import aiosqlite

from ..database import get_db
from ..models import (
    FeedbackCreate, FeedbackResponse, FeedbackStats,
    WeightsResponse, WeightsUpdate
)
from ..engines.pipeline import (
    compute_weight_adjustments, DEFAULT_WEIGHTS, FEEDBACK_REASONS, LEARNING_CONFIG
)

router = APIRouter(prefix="/api/feedback", tags=["feedback"])


@router.post("", response_model=FeedbackResponse)
async def submit_feedback(
    feedback: FeedbackCreate,
    db: aiosqlite.Connection = Depends(get_db)
):
    """
    提交用户反馈（highlight 或 delete）
    自动获取该资讯的打分维度数据，并触发权重调整检查
    """
    # 验证 news_id 存在
    cursor = await db.execute("SELECT id FROM cleaned_news WHERE id = ?", (feedback.news_id,))
    if not await cursor.fetchone():
        raise HTTPException(status_code=404, detail=f"资讯 {feedback.news_id} 不存在")

    # 获取该资讯的打分数据
    cursor = await db.execute(
        "SELECT geo_frequency_score, source_authority_score, platform_exposure_score, "
        "target_alignment_score, info_value_score FROM scored_news WHERE news_id = ? "
        "ORDER BY scored_at DESC LIMIT 1",
        (feedback.news_id,)
    )
    score_row = await cursor.fetchone()
    dim_scores = {}
    if score_row:
        dim_scores = {
            "geo_frequency": score_row[0] or 0,
            "source_authority": score_row[1] or 0,
            "platform_exposure": score_row[2] or 0,
            "target_alignment": score_row[3] or 0,
            "info_value": score_row[4] or 0,
        }

    # 获取资讯元数据
    cursor = await db.execute(
        "SELECT source_name, content_type, mentioned_vendors FROM cleaned_news WHERE id = ?",
        (feedback.news_id,)
    )
    meta_row = await cursor.fetchone()
    metadata = {}
    if meta_row:
        metadata = {
            "source_name": meta_row[0] or "",
            "content_type": meta_row[1] or "",
            "mentioned_vendors": json.loads(meta_row[2]) if meta_row[2] else [],
        }

    # 写入反馈
    fb_id = f"fb_{datetime.now().strftime('%Y%m%d%H%M%S')}_{uuid.uuid4().hex[:6]}"
    await db.execute(
        "INSERT INTO user_feedback (id, news_id, action, reason, dimension_scores, metadata) "
        "VALUES (?,?,?,?,?,?)",
        (fb_id, feedback.news_id, feedback.action, feedback.reason,
         json.dumps(dim_scores, ensure_ascii=False),
         json.dumps(metadata, ensure_ascii=False))
    )

    # 更新来源黑白名单
    source_name = metadata.get("source_name", "")
    if source_name:
        await _update_source_lists(db, source_name, feedback.action)

    # 检查是否需要触发权重调整
    count_row = await (await db.execute("SELECT COUNT(*) FROM user_feedback")).fetchone()
    total_fb = count_row[0]

    if total_fb >= LEARNING_CONFIG["min_feedback_for_adjust"]:
        await _try_adjust_weights(db)

    await db.commit()

    return FeedbackResponse(
        id=fb_id,
        news_id=feedback.news_id,
        action=feedback.action,
        reason=feedback.reason,
        dimension_scores=dim_scores,
        created_at=datetime.now().isoformat(),
    )


async def _update_source_lists(db: aiosqlite.Connection, source: str, action: str):
    """根据反馈维护来源黑白名单"""
    cursor = await db.execute(
        "SELECT action, COUNT(*) FROM user_feedback "
        "WHERE metadata LIKE ? GROUP BY action",
        (f'%"source_name": "{source}"%',)
    )
    stats = dict(await cursor.fetchall()) if cursor else {}
    hl = stats.get("highlight", 0)
    dl = stats.get("delete", 0)

    if dl >= 3 and dl > hl * 2:
        await db.execute(
            "INSERT OR REPLACE INTO source_lists (source_name, list_type, reason) VALUES (?,?,?)",
            (source, "blacklist", f"连续被否决 {dl} 次")
        )
        await db.execute("DELETE FROM source_lists WHERE source_name = ? AND list_type = 'whitelist'", (source,))
    elif hl >= 3 and hl > dl * 2:
        await db.execute(
            "INSERT OR REPLACE INTO source_lists (source_name, list_type, reason) VALUES (?,?,?)",
            (source, "whitelist", f"连续被认可 {hl} 次")
        )
        await db.execute("DELETE FROM source_lists WHERE source_name = ? AND list_type = 'blacklist'", (source,))


async def _try_adjust_weights(db: aiosqlite.Connection):
    """尝试根据反馈调整权重"""
    # 获取所有反馈
    cursor = await db.execute(
        "SELECT action, dimension_scores FROM user_feedback ORDER BY created_at ASC"
    )
    rows = await cursor.fetchall()
    feedbacks = []
    for r in rows:
        ds = json.loads(r[1]) if r[1] else {}
        feedbacks.append({"action": r[0], "dimension_scores": ds})

    # 获取当前权重
    cursor = await db.execute("SELECT * FROM scoring_weights WHERE is_active = 1 ORDER BY id DESC LIMIT 1")
    w_row = await cursor.fetchone()
    current = DEFAULT_WEIGHTS.copy()
    if w_row:
        current = {
            "geo_frequency": w_row[1], "source_authority": w_row[2],
            "platform_exposure": w_row[3], "target_alignment": w_row[4],
            "info_value": w_row[5],
        }

    # 计算调整
    result = compute_weight_adjustments(feedbacks, current)
    if result["confidence"] >= LEARNING_CONFIG["confidence_threshold"]:
        nw = result["new_weights"]
        # 标记旧权重为非活跃
        await db.execute("UPDATE scoring_weights SET is_active = 0 WHERE is_active = 1")
        # 插入新权重
        await db.execute(
            "INSERT INTO scoring_weights (geo_frequency, source_authority, platform_exposure, "
            "target_alignment, info_value, is_active, confidence, adjustment_reason) "
            "VALUES (?,?,?,?,?,1,?,?)",
            (nw["geo_frequency"], nw["source_authority"], nw["platform_exposure"],
             nw["target_alignment"], nw["info_value"],
             result["confidence"], result["analysis"])
        )


@router.get("/stats", response_model=FeedbackStats)
async def get_feedback_stats(db: aiosqlite.Connection = Depends(get_db)):
    """获取反馈统计"""
    total = (await (await db.execute("SELECT COUNT(*) FROM user_feedback")).fetchone())[0]
    hl = (await (await db.execute("SELECT COUNT(*) FROM user_feedback WHERE action='highlight'")).fetchone())[0]
    dl = (await (await db.execute("SELECT COUNT(*) FROM user_feedback WHERE action='delete'")).fetchone())[0]

    # 黑白名单
    bl_cursor = await db.execute("SELECT source_name FROM source_lists WHERE list_type='blacklist'")
    blacklist = [r[0] for r in await bl_cursor.fetchall()]
    wl_cursor = await db.execute("SELECT source_name FROM source_lists WHERE list_type='whitelist'")
    whitelist = [r[0] for r in await wl_cursor.fetchall()]

    # 原因分布
    reason_cursor = await db.execute("SELECT reason, COUNT(*) FROM user_feedback GROUP BY reason ORDER BY COUNT(*) DESC")
    reasons = dict(await reason_cursor.fetchall())

    # 权重调整次数
    wc = (await (await db.execute("SELECT COUNT(*) FROM scoring_weights")).fetchone())[0]

    return FeedbackStats(
        total_feedbacks=total, highlight_count=hl, delete_count=dl,
        source_blacklist=blacklist, source_whitelist=whitelist,
        reason_distribution=reasons, weight_adjustments_count=wc
    )


@router.get("/reasons")
async def get_feedback_reasons():
    """获取可用的反馈归因选项"""
    return FEEDBACK_REASONS


@router.get("/weights", response_model=WeightsResponse)
async def get_current_weights(db: aiosqlite.Connection = Depends(get_db)):
    """获取当前活跃权重"""
    cursor = await db.execute("SELECT * FROM scoring_weights WHERE is_active = 1 ORDER BY id DESC LIMIT 1")
    row = await cursor.fetchone()
    if not row:
        return WeightsResponse()
    return WeightsResponse(
        id=row[0], geo_frequency=row[1], source_authority=row[2],
        platform_exposure=row[3], target_alignment=row[4], info_value=row[5],
        is_active=bool(row[6]), confidence=row[7] or 0,
        adjustment_reason=row[8] or "", created_at=row[9] or ""
    )


@router.put("/weights", response_model=WeightsResponse)
async def update_weights(
    weights: WeightsUpdate,
    db: aiosqlite.Connection = Depends(get_db)
):
    """手动更新权重"""
    w = weights.model_dump()
    total = sum(w.values())
    w = {k: round(v / total, 6) for k, v in w.items()}

    await db.execute("UPDATE scoring_weights SET is_active = 0 WHERE is_active = 1")
    await db.execute(
        "INSERT INTO scoring_weights (geo_frequency, source_authority, platform_exposure, "
        "target_alignment, info_value, is_active, adjustment_reason) "
        "VALUES (?,?,?,?,?,1,'手动调整')",
        (w["geo_frequency"], w["source_authority"], w["platform_exposure"],
         w["target_alignment"], w["info_value"])
    )
    await db.commit()

    cursor = await db.execute("SELECT * FROM scoring_weights WHERE is_active = 1 ORDER BY id DESC LIMIT 1")
    row = await cursor.fetchone()
    return WeightsResponse(
        id=row[0], geo_frequency=row[1], source_authority=row[2],
        platform_exposure=row[3], target_alignment=row[4], info_value=row[5],
        is_active=True, confidence=0, adjustment_reason="手动调整", created_at=row[9] or ""
    )


@router.get("/weights/history")
async def get_weights_history(
    limit: int = 20,
    db: aiosqlite.Connection = Depends(get_db)
):
    """获取权重调整历史"""
    cursor = await db.execute(
        "SELECT * FROM scoring_weights ORDER BY id DESC LIMIT ?", (limit,)
    )
    rows = await cursor.fetchall()
    return [
        WeightsResponse(
            id=r[0], geo_frequency=r[1], source_authority=r[2],
            platform_exposure=r[3], target_alignment=r[4], info_value=r[5],
            is_active=bool(r[6]), confidence=r[7] or 0,
            adjustment_reason=r[8] or "", created_at=r[9] or ""
        ) for r in rows
    ]
