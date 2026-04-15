"""
清洗/打分/反馈引擎集成模块
将 Skill 中的三个引擎逻辑集成到后端服务中
"""
import json
import hashlib
import re
import math
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from difflib import SequenceMatcher
from collections import defaultdict

# ============================================================
# 来源标准化映射 (from cleanse_engine)
# ============================================================
SOURCE_NORMALIZATION = {
    "aliyun": "阿里云", "alicloud": "阿里云", "alibaba cloud": "阿里云", "阿里": "阿里云",
    "volcengine": "火山引擎", "volcano engine": "火山引擎", "字节云": "火山引擎",
    "baidu cloud": "百度智能云", "百度云": "百度智能云", "baidu ai cloud": "百度智能云",
    "tencent cloud": "腾讯云", "tencentcloud": "腾讯云",
    "huawei cloud": "华为云", "huaweicloud": "华为云",
    "amazon web services": "AWS", "amazon aws": "AWS",
    "microsoft azure": "Azure", "ms azure": "Azure",
    "google cloud platform": "Google Cloud", "gcp": "Google Cloud", "谷歌云": "Google Cloud",
    "36kr": "36氪", "huxiu": "虎嗅", "tmtpost": "钛媒体", "geekpark": "极客公园",
    "techcrunch": "TechCrunch", "theverge": "The Verge", "the verge": "The Verge",
    "reuters": "Reuters", "bloomberg": "Bloomberg",
}

VENDOR_KEYWORDS = {
    "阿里云": ["阿里云", "aliyun", "alicloud", "通义千问", "qwen", "alibaba cloud"],
    "火山引擎": ["火山引擎", "volcengine", "豆包", "doubao", "字节跳动"],
    "百度智能云": ["百度智能云", "百度云", "文心一言", "ernie", "baidu cloud"],
    "腾讯云": ["腾讯云", "tencent cloud", "混元", "hunyuan"],
    "华为云": ["华为云", "huawei cloud", "盘古", "pangu"],
    "AWS": ["aws", "amazon web services", "bedrock", "sagemaker"],
    "Azure": ["azure", "微软云", "microsoft azure", "copilot"],
    "Google Cloud": ["google cloud", "gcp", "gemini", "vertex ai", "谷歌云"],
}

CONTENT_TYPE_KEYWORDS = {
    "战略发布": ["战略", "策略", "布局", "路线图", "roadmap", "愿景"],
    "产品发布": ["发布", "推出", "上线", "launch", "release", "新品", "升级"],
    "价格调整": ["价格", "降价", "涨价", "免费", "pricing", "定价", "成本"],
    "市场份额": ["市场份额", "market share", "排名", "ranking", "占比"],
    "财报数据": ["财报", "营收", "revenue", "利润", "profit", "业绩"],
    "技术突破": ["技术", "突破", "benchmark", "性能", "模型", "算法"],
    "生态合作": ["合作", "生态", "伙伴", "partner", "联盟"],
    "行业报告": ["报告", "研究", "白皮书", "report", "analysis"],
}

SOURCE_AUTHORITY_TIERS = {
    "tier1": {
        "score_range": (90, 100),
        "sources": ["云厂商官网", "官方博客", "新闻稿", "IDC", "Gartner", "Forrester", "Omdia",
                     "沙利文", "信通院", "白皮书", "财报", "大会", "发布会", "re:Invent",
                     "Cloud Next", "Ignite", "云栖大会", "HC大会", "百度世界", "数字生态"]
    },
    "tier2": {
        "score_range": (70, 89),
        "sources": ["36氪", "虎嗅", "钛媒体", "极客公园", "Reuters", "Bloomberg", "TechCrunch",
                     "The Verge", "InfoQ", "CSDN", "财新", "第一财经", "Synergy", "Canalys",
                     "界面", "新浪", "东方财富", "腾讯新闻"]
    },
    "tier3": {
        "score_range": (50, 69),
        "sources": ["微信公众号", "知乎", "GitHub", "技术博客", "LinkedIn", "Twitter", "arXiv"]
    },
    "tier4": {
        "score_range": (30, 49),
        "sources": ["微博", "抖音", "B站", "个人博客", "小红书", "百家号", "头条号"]
    },
    "tier5": {
        "score_range": (0, 29),
        "sources": ["匿名来源", "未知来源", "营销软文", "广告", "用户评论", "贴吧"]
    }
}

DEFAULT_WEIGHTS = {
    "geo_frequency": 0.15,
    "source_authority": 0.30,
    "platform_exposure": 0.15,
    "target_alignment": 0.25,
    "info_value": 0.15
}

LEARNING_CONFIG = {
    "learning_rate": 0.05,
    "min_weight": 0.05,
    "max_weight": 0.50,
    "decay_factor": 0.95,
    "min_feedback_for_adjust": 5,
    "confidence_threshold": 0.6,
}


# ============================================================
# 清洗引擎
# ============================================================

def normalize_text(text: str) -> str:
    if not text:
        return ""
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"[\u200b\u200c\u200d\ufeff]", "", text)
    return text


def normalize_source(source: str) -> str:
    if not source:
        return "未知来源"
    lower = source.lower().strip()
    for key, normalized in SOURCE_NORMALIZATION.items():
        if key in lower:
            return normalized
    return source.strip()


def extract_vendors(text: str) -> List[str]:
    vendors = []
    lower_text = text.lower()
    for vendor, keywords in VENDOR_KEYWORDS.items():
        for kw in keywords:
            if kw.lower() in lower_text:
                vendors.append(vendor)
                break
    return vendors


def classify_content_type(text: str) -> str:
    lower_text = text.lower()
    type_scores = {}
    for ctype, keywords in CONTENT_TYPE_KEYWORDS.items():
        score = sum(1 for kw in keywords if kw.lower() in lower_text)
        if score > 0:
            type_scores[ctype] = score
    if type_scores:
        return max(type_scores, key=type_scores.get)
    return "其他"


def compute_fingerprint(title: str, content: str = "") -> str:
    text = normalize_text(title) + normalize_text(content[:200])
    text = re.sub(r"[^\w\u4e00-\u9fff]", "", text.lower())
    return hashlib.md5(text.encode("utf-8")).hexdigest()


def text_similarity(t1: str, t2: str) -> float:
    if not t1 or not t2:
        return 0.0
    return SequenceMatcher(None, t1[:500], t2[:500]).ratio()


def cleanse_item(item: Dict) -> Dict:
    """清洗单条数据"""
    issues = []
    if not item.get("title"):
        issues.append("missing_title")
    if not item.get("source_name") and not item.get("source_url"):
        issues.append("missing_source")
    if not item.get("publish_date"):
        issues.append("missing_date")

    item["title"] = normalize_text(item.get("title", ""))
    item["content"] = normalize_text(item.get("content", ""))
    item["source_name"] = normalize_source(item.get("source_name", ""))

    full_text = item.get("title", "") + " " + item.get("content", "")
    if not item.get("mentioned_vendors"):
        item["mentioned_vendors"] = extract_vendors(full_text)
    if not item.get("content_type"):
        item["content_type"] = classify_content_type(full_text)

    item["content_length"] = len(item.get("content", ""))

    content = item.get("content", "")
    if not item.get("has_quantitative_data"):
        item["has_quantitative_data"] = bool(re.search(r"\d+\.?\d*\s*[%亿万美元元]", content))
    if not item.get("has_clear_conclusion"):
        conclusion_kw = ["结论", "总结", "意味着", "表明", "说明", "预计", "预测", "认为"]
        item["has_clear_conclusion"] = any(kw in content for kw in conclusion_kw)

    item["validation_issues"] = issues
    item["is_valid"] = len(issues) == 0
    return item


def deduplicate_items(items: List[Dict], threshold: float = 0.75) -> Tuple[List[Dict], List[Dict]]:
    """去重"""
    seen_fps = {}
    unique, dups = [], []
    for item in items:
        fp = compute_fingerprint(item.get("title", ""), item.get("content", ""))
        if fp in seen_fps:
            existing = seen_fps[fp]
            existing["cross_validation_count"] = existing.get("cross_validation_count", 1) + 1
            dups.append(item)
            continue

        is_dup = False
        for existing in unique:
            sim = text_similarity(
                item.get("title", "") + item.get("content", "")[:200],
                existing.get("title", "") + existing.get("content", "")[:200]
            )
            if sim >= threshold:
                existing["cross_validation_count"] = existing.get("cross_validation_count", 1) + 1
                dups.append(item)
                is_dup = True
                break

        if not is_dup:
            seen_fps[fp] = item
            item["cross_validation_count"] = item.get("cross_validation_count", 1)
            unique.append(item)

    return unique, dups


def cleanse_pipeline(raw_items: List[Dict]) -> Dict:
    """完整清洗管线"""
    validated = [cleanse_item(item) for item in raw_items]
    valid = [i for i in validated if i.get("is_valid", False)]
    invalid = [i for i in validated if not i.get("is_valid", False)]
    unique, dups = deduplicate_items(valid)

    return {
        "cleaned_items": unique,
        "duplicates": dups,
        "invalid_items": invalid,
        "stats": {
            "input_count": len(raw_items),
            "valid_count": len(valid),
            "invalid_count": len(invalid),
            "unique_count": len(unique),
            "duplicate_count": len(dups),
        }
    }


# ============================================================
# 打分引擎
# ============================================================

def score_geo_frequency(item: Dict) -> float:
    score = 0.0
    ic = item.get("search_index_count", 0)
    if ic >= 100: score += 40
    elif ic >= 50: score += 30
    elif ic >= 20: score += 20
    elif ic >= 5: score += 10
    else: score += 5

    score += min(item.get("keyword_heat", 0) * 0.3, 30)
    score += min(item.get("search_engine_coverage", 0) * 30, 30)
    return min(score, 100)


def score_source_authority(item: Dict) -> float:
    source_type = item.get("source_type", "未知来源")
    source_name = item.get("source_name", "")
    base_score = 20

    for tier_key, tier_info in SOURCE_AUTHORITY_TIERS.items():
        for s in tier_info["sources"]:
            if s.lower() in source_type.lower() or s.lower() in source_name.lower():
                low, high = tier_info["score_range"]
                base_score = (low + high) / 2
                break

    if item.get("is_primary_source"):
        base_score = min(base_score * 1.15, 100)
    if item.get("is_verified"):
        base_score = min(base_score + 5, 100)
    return base_score


def score_platform_exposure(item: Dict) -> float:
    score = 0.0
    pc = item.get("platform_count", 1)
    if pc >= 10: score += 40
    elif pc >= 5: score += 30
    elif pc >= 3: score += 20
    elif pc >= 2: score += 15
    else: score += 5

    si = item.get("social_interactions", 0)
    if si >= 100000: score += 35
    elif si >= 10000: score += 25
    elif si >= 1000: score += 15
    elif si >= 100: score += 8
    else: score += 3

    ss = item.get("spread_speed_24h", 0)
    if ss >= 50: score += 25
    elif ss >= 20: score += 18
    elif ss >= 5: score += 10
    else: score += 2
    return min(score, 100)


def score_target_alignment(item: Dict) -> float:
    score = 0.0
    MONITORED = ["阿里云", "火山引擎", "百度智能云", "腾讯云", "华为云", "AWS", "Azure", "Google Cloud"]
    mv = item.get("mentioned_vendors", [])
    match_count = sum(1 for v in mv if v in MONITORED)
    if match_count >= 3: score += 30
    elif match_count >= 2: score += 25
    elif match_count >= 1: score += 20
    else: score += 5

    HIGH = ["战略发布", "产品发布", "价格调整", "市场份额", "财报数据", "技术突破", "生态合作"]
    MED = ["人事变动", "行业报告", "政策解读"]
    ct = item.get("content_type", "")
    if ct in HIGH: score += 40
    elif ct in MED: score += 25
    else: score += 10

    score += item.get("keyword_relevance", 0) * 30
    return min(score, 100)


def score_info_value(item: Dict) -> float:
    score = 0.0
    pub_str = item.get("publish_date", "")
    if pub_str:
        try:
            pub = datetime.fromisoformat(pub_str.replace("Z", "+00:00"))
            now = datetime.now(pub.tzinfo) if pub.tzinfo else datetime.now()
            hours = (now - pub).total_seconds() / 3600
            if hours <= 24: score += 25
            elif hours <= 48: score += 20
            elif hours <= 72: score += 15
            elif hours <= 168: score += 10
            else: score += 5
        except (ValueError, TypeError):
            score += 5
    else:
        score += 5

    if item.get("is_exclusive"): score += 25
    elif item.get("is_first_report"): score += 20
    else: score += 8

    hd = item.get("has_quantitative_data", False)
    hc = item.get("has_clear_conclusion", False)
    if hd and hc: score += 25
    elif hd: score += 18
    elif hc: score += 12
    else: score += 5

    cl = item.get("content_length", 0)
    if cl >= 3000: score += 25
    elif cl >= 1500: score += 18
    elif cl >= 500: score += 12
    else: score += 5
    return min(score, 100)


def get_confidence_level(score: float) -> str:
    if score >= 85: return "极高可信"
    elif score >= 70: return "高可信"
    elif score >= 50: return "中等可信"
    elif score >= 30: return "低可信"
    else: return "存疑"


def score_single_item(item: Dict, weights: Dict) -> Dict:
    """打分单条"""
    scores = {
        "geo_frequency": score_geo_frequency(item),
        "source_authority": score_source_authority(item),
        "platform_exposure": score_platform_exposure(item),
        "target_alignment": score_target_alignment(item),
        "info_value": score_info_value(item)
    }
    composite = sum(scores[d] * weights.get(d, DEFAULT_WEIGHTS[d]) for d in scores)

    cv = item.get("cross_validation_count", 0)
    if cv >= 3:
        composite = min(composite * 1.10, 100)
    elif cv >= 2:
        composite = min(composite * 1.05, 100)

    return {
        "dimension_scores": scores,
        "composite_score": round(composite, 2),
        "confidence_level": get_confidence_level(composite),
        "cross_validated": cv >= 2,
    }


def score_and_rank(items: List[Dict], weights: Optional[Dict] = None) -> List[Dict]:
    """批量打分并排序"""
    w = weights or DEFAULT_WEIGHTS
    total = sum(w.values())
    if abs(total - 1.0) > 0.01:
        w = {k: v / total for k, v in w.items()}

    results = []
    for item in items:
        scored = score_single_item(item, w)
        scored["item"] = item
        results.append(scored)

    results.sort(key=lambda x: x["composite_score"], reverse=True)
    for rank, r in enumerate(results, 1):
        r["rank"] = rank
    return results


# ============================================================
# 反馈学习引擎
# ============================================================

FEEDBACK_REASONS = {
    "highlight": ["信息有价值", "数据准确", "来源可靠", "与目标高度相关", "独家信息", "战略参考价值高"],
    "delete": ["信息不真实", "信息无价值", "信息过时", "来源不可靠", "与目标无关", "重复内容", "营销软文", "标题党", "数据失实"]
}


def compute_weight_adjustments(feedbacks: List[Dict], current_weights: Dict) -> Dict:
    """基于反馈计算权重调整"""
    if len(feedbacks) < LEARNING_CONFIG["min_feedback_for_adjust"]:
        return {
            "new_weights": current_weights,
            "adjustments": {},
            "confidence": 0,
            "analysis": f"反馈不足 ({len(feedbacks)}/{LEARNING_CONFIG['min_feedback_for_adjust']})"
        }

    dims = list(current_weights.keys())
    gradients = {d: 0.0 for d in dims}
    valid_count = 0

    for i, fb in enumerate(feedbacks):
        scores = fb.get("dimension_scores", {})
        if not scores:
            continue
        valid_count += 1
        direction = 1 if fb["action"] == "highlight" else -1
        age = len(feedbacks) - i - 1
        time_weight = LEARNING_CONFIG["decay_factor"] ** age
        avg = sum(scores.get(d, 50) for d in dims) / len(dims)

        for d in dims:
            deviation = (scores.get(d, 50) - avg) / 100
            gradients[d] += direction * deviation * time_weight

    if valid_count == 0:
        return {"new_weights": current_weights, "adjustments": {}, "confidence": 0, "analysis": "无有效反馈"}

    max_g = max(abs(g) for g in gradients.values()) or 1
    gradients = {d: g / max_g for d, g in gradients.items()}

    lr = LEARNING_CONFIG["learning_rate"]
    adjustments, new_w = {}, {}
    for d in dims:
        adj = lr * gradients[d]
        nw = max(LEARNING_CONFIG["min_weight"], min(LEARNING_CONFIG["max_weight"], current_weights[d] + adj))
        adjustments[d] = round(adj, 6)
        new_w[d] = nw

    total = sum(new_w.values())
    new_w = {d: round(w / total, 6) for d, w in new_w.items()}
    confidence = min(valid_count / 20, 1.0)

    return {
        "new_weights": new_w,
        "adjustments": adjustments,
        "confidence": round(confidence, 4),
        "analysis": "权重已根据用户反馈调整",
        "valid_feedbacks": valid_count,
    }
