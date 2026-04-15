"""
Pydantic 数据模型定义
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict
from datetime import datetime


# ==================== News Models ====================

class NewsItemBase(BaseModel):
    title: str
    content: str = ""
    source_name: str = ""
    source_type: str = ""
    source_url: str = ""
    publish_date: str = ""
    mentioned_vendors: List[str] = []
    content_type: str = ""
    is_primary_source: bool = False
    is_verified: bool = False
    search_index_count: int = 0
    keyword_heat: float = 0
    search_engine_coverage: float = 0
    platform_count: int = 1
    social_interactions: int = 0
    spread_speed_24h: int = 0
    keyword_relevance: float = 0
    is_exclusive: bool = False
    is_first_report: bool = False
    has_quantitative_data: bool = False
    has_clear_conclusion: bool = False
    tags: List[str] = []


class NewsItemCreate(NewsItemBase):
    id: Optional[str] = None


class NewsItemResponse(NewsItemBase):
    id: str
    content_length: int = 0
    # Scoring fields (populated after scoring)
    composite_score: Optional[float] = None
    confidence_level: Optional[str] = None
    rank_position: Optional[int] = None
    dimension_scores: Optional[Dict[str, float]] = None
    cross_validated: bool = False
    # Feedback status
    user_action: Optional[str] = None


class ScoredNewsResponse(BaseModel):
    id: str
    title: str
    content: str = ""
    source_name: str = ""
    source_url: str = ""
    publish_date: str = ""
    mentioned_vendors: List[str] = []
    content_type: str = ""
    composite_score: float
    confidence_level: str = ""
    rank_position: int = 0
    dimension_scores: Dict[str, float] = {}
    cross_validated: bool = False
    user_action: Optional[str] = None
    has_quantitative_data: bool = False
    has_clear_conclusion: bool = False
    content_length: int = 0


# ==================== Feedback Models ====================

class FeedbackCreate(BaseModel):
    news_id: str
    action: str = Field(..., pattern="^(highlight|delete)$")
    reason: str = ""


class FeedbackResponse(BaseModel):
    id: str
    news_id: str
    action: str
    reason: str
    dimension_scores: Dict[str, float] = {}
    created_at: str = ""


class FeedbackStats(BaseModel):
    total_feedbacks: int = 0
    highlight_count: int = 0
    delete_count: int = 0
    source_blacklist: List[str] = []
    source_whitelist: List[str] = []
    reason_distribution: Dict[str, int] = {}
    weight_adjustments_count: int = 0


# ==================== Weights Models ====================

class WeightsResponse(BaseModel):
    id: int = 0
    geo_frequency: float = 0.15
    source_authority: float = 0.30
    platform_exposure: float = 0.15
    target_alignment: float = 0.25
    info_value: float = 0.15
    is_active: bool = True
    confidence: float = 0
    adjustment_reason: str = ""
    created_at: str = ""


class WeightsUpdate(BaseModel):
    geo_frequency: float = Field(0.15, ge=0.05, le=0.50)
    source_authority: float = Field(0.30, ge=0.05, le=0.50)
    platform_exposure: float = Field(0.15, ge=0.05, le=0.50)
    target_alignment: float = Field(0.25, ge=0.05, le=0.50)
    info_value: float = Field(0.15, ge=0.05, le=0.50)


# ==================== Timeline Models ====================

class TimelineEventBase(BaseModel):
    date: str
    vendor: str
    event_type: str = ""
    importance: str = "normal"
    title: str
    description: str = ""
    source: str = ""


class TimelineEventCreate(TimelineEventBase):
    id: Optional[str] = None


class TimelineEventResponse(TimelineEventBase):
    id: str
    created_at: str = ""


# ==================== Strategy Models ====================

class StrategyResponse(BaseModel):
    id: int = 0
    priority: str = "medium"
    title: str
    items: List[str] = []
    category: str = ""
    generated_at: str = ""


class CurrentPositioning(BaseModel):
    title: str = ""
    points: List[str] = []


class StrategyOverview(BaseModel):
    current_positioning: CurrentPositioning
    strategies: List[StrategyResponse] = []


# ==================== Dashboard Models ====================

class DashboardStats(BaseModel):
    total_news: int = 0
    news_change: str = ""
    vendor_count: int = 8
    event_count: int = 0
    strategy_count: int = 0
    last_updated: str = ""
    high_confidence_count: int = 0
    avg_score: float = 0


# ==================== Pipeline Models ====================

class PipelineResult(BaseModel):
    raw_count: int = 0
    cleaned_count: int = 0
    duplicate_count: int = 0
    invalid_count: int = 0
    scored_count: int = 0
    avg_score: float = 0
    high_confidence_count: int = 0
    processing_time_ms: float = 0
