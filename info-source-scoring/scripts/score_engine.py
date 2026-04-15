#!/usr/bin/env python3
"""
信息来源打分引擎 (Info Source Scoring Engine)

多维度加权打分系统，对云厂商情报来源进行质量评估与精排。
支持动态因子调整、用户反馈学习、交叉验证。

使用方式:
    python3 score_engine.py --input <json_file> [--weights <weights_json>] [--output <output_json>]

输入 JSON 格式: 见 references/data_schema.md
"""

import json
import sys
import argparse
import math
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple

# ============================================================
# 默认权重配置
# ============================================================
DEFAULT_WEIGHTS = {
    "geo_frequency": 0.15,        # GEO检索内容频次
    "source_authority": 0.30,     # 内容来源权威性
    "platform_exposure": 0.15,    # 平台曝光数量
    "target_alignment": 0.25,     # 与目标的对齐度
    "info_value": 0.15            # 信息价值判断
}

# ============================================================
# 来源权威性分级映射
# ============================================================
SOURCE_AUTHORITY_TIERS = {
    # T1 - 最高权威 (90-100分)
    "tier1": {
        "score_range": (90, 100),
        "sources": [
            "云厂商官网", "云厂商官方博客", "官方新闻稿",
            "IDC", "Gartner", "Forrester", "Omdia", "沙利文",
            "信通院", "中国信息通信研究院",
            "白皮书", "官方财报", "SEC Filing", "年度报告",
            "云厂商大会", "发布会", "开发者大会",
            "AWS re:Invent", "Google Cloud Next", "Microsoft Ignite",
            "阿里云栖大会", "华为HC大会", "百度世界大会",
            "腾讯全球数字生态大会", "火山引擎Force大会"
        ]
    },
    # T2 - 高权威 (70-89分)
    "tier2": {
        "score_range": (70, 89),
        "sources": [
            "36氪", "虎嗅", "钛媒体", "极客公园",
            "Reuters", "Bloomberg", "TechCrunch", "The Verge",
            "InfoQ", "CSDN", "开源中国",
            "财新", "第一财经", "经济观察报",
            "Synergy Research", "Canalys",
            "政府公报", "监管文件"
        ]
    },
    # T3 - 中等权威 (50-69分)
    "tier3": {
        "score_range": (50, 69),
        "sources": [
            "微信公众号(认证)", "知乎专栏(认证)",
            "行业垂直媒体", "专业论坛",
            "学术论文", "arXiv",
            "GitHub官方仓库", "技术博客(知名)",
            "LinkedIn", "Twitter/X(认证账号)"
        ]
    },
    # T4 - 一般来源 (30-49分)
    "tier4": {
        "score_range": (30, 49),
        "sources": [
            "微博", "抖音", "B站",
            "个人博客", "小红书",
            "百度百家号", "头条号",
            "未认证社交媒体", "论坛帖子"
        ]
    },
    # T5 - 低权威 (0-29分)
    "tier5": {
        "score_range": (0, 29),
        "sources": [
            "匿名来源", "未知来源", "转载无出处",
            "营销软文", "广告内容",
            "用户评论", "贴吧"
        ]
    }
}

# ============================================================
# 核心打分函数
# ============================================================

def score_geo_frequency(item: Dict) -> float:
    """
    GEO检索内容频次打分 (0-100)
    
    评估维度：
    - 该信息在搜索引擎中被索引和检索的频次
    - 相关关键词的搜索热度
    - 信息在不同搜索引擎中的覆盖度
    """
    score = 0.0
    
    # 搜索引擎索引数量
    index_count = item.get("search_index_count", 0)
    if index_count >= 100:
        score += 40
    elif index_count >= 50:
        score += 30
    elif index_count >= 20:
        score += 20
    elif index_count >= 5:
        score += 10
    else:
        score += 5
    
    # 关键词搜索热度 (0-100的标准化值)
    keyword_heat = item.get("keyword_heat", 0)
    score += min(keyword_heat * 0.3, 30)
    
    # 多搜索引擎覆盖度 (覆盖的引擎数 / 总引擎数)
    engine_coverage = item.get("search_engine_coverage", 0)
    score += min(engine_coverage * 30, 30)
    
    return min(score, 100)


def score_source_authority(item: Dict) -> float:
    """
    内容来源权威性打分 (0-100)
    
    评估维度：
    - 来源所属权威等级 (T1-T5)
    - 作者/机构影响力
    - 是否为一手信息
    """
    source_type = item.get("source_type", "未知来源")
    source_name = item.get("source_name", "")
    is_primary = item.get("is_primary_source", False)
    
    # 查找来源等级
    base_score = 20  # 默认未知来源
    for tier_key, tier_info in SOURCE_AUTHORITY_TIERS.items():
        for s in tier_info["sources"]:
            if s.lower() in source_type.lower() or s.lower() in source_name.lower():
                low, high = tier_info["score_range"]
                base_score = (low + high) / 2
                break
    
    # 一手信息加成
    if is_primary:
        base_score = min(base_score * 1.15, 100)
    
    # 机构认证加成
    if item.get("is_verified", False):
        base_score = min(base_score + 5, 100)
    
    return base_score


def score_platform_exposure(item: Dict) -> float:
    """
    平台曝光数量打分 (0-100)
    
    评估维度：
    - 信息被多少个平台/渠道报道
    - 社交媒体互动量 (点赞/转发/评论)
    - 信息传播速度
    """
    score = 0.0
    
    # 跨平台报道数量
    platform_count = item.get("platform_count", 1)
    if platform_count >= 10:
        score += 40
    elif platform_count >= 5:
        score += 30
    elif platform_count >= 3:
        score += 20
    elif platform_count >= 2:
        score += 15
    else:
        score += 5
    
    # 社交互动量 (标准化到0-100)
    interactions = item.get("social_interactions", 0)
    if interactions >= 100000:
        score += 35
    elif interactions >= 10000:
        score += 25
    elif interactions >= 1000:
        score += 15
    elif interactions >= 100:
        score += 8
    else:
        score += 3
    
    # 传播速度 (24h内被转载次数)
    spread_speed = item.get("spread_speed_24h", 0)
    if spread_speed >= 50:
        score += 25
    elif spread_speed >= 20:
        score += 18
    elif spread_speed >= 5:
        score += 10
    else:
        score += 2
    
    return min(score, 100)


def score_target_alignment(item: Dict) -> float:
    """
    与目标的对齐度打分 (0-100)
    
    评估维度：
    - 内容与云市场竞争分析的相关度
    - 涉及的厂商是否在监控列表中
    - 内容类型匹配度 (战略/产品/价格/技术/市场)
    """
    score = 0.0
    
    # 目标厂商相关度
    MONITORED_VENDORS = [
        "阿里云", "火山引擎", "百度智能云", "腾讯云",
        "华为云", "AWS", "Azure", "Google Cloud"
    ]
    mentioned_vendors = item.get("mentioned_vendors", [])
    vendor_match = sum(1 for v in mentioned_vendors if v in MONITORED_VENDORS)
    if vendor_match >= 3:
        score += 30
    elif vendor_match >= 2:
        score += 25
    elif vendor_match >= 1:
        score += 20
    else:
        score += 5
    
    # 内容类型匹配度
    HIGH_VALUE_TYPES = ["战略发布", "产品发布", "价格调整", "市场份额", "财报数据", "技术突破", "生态合作"]
    MEDIUM_VALUE_TYPES = ["人事变动", "融资消息", "行业报告", "政策解读", "技术评测"]
    content_type = item.get("content_type", "")
    if content_type in HIGH_VALUE_TYPES:
        score += 40
    elif content_type in MEDIUM_VALUE_TYPES:
        score += 25
    else:
        score += 10
    
    # 关键词匹配度 (0-1)
    keyword_relevance = item.get("keyword_relevance", 0)
    score += keyword_relevance * 30
    
    return min(score, 100)


def score_info_value(item: Dict) -> float:
    """
    信息价值判断打分 (0-100)
    
    评估维度：
    - 信息的时效性
    - 信息的独特性/稀缺性
    - 信息的可操作性 (是否有明确的数据/结论)
    - 内容深度
    """
    score = 0.0
    
    # 时效性 (基于发布时间)
    pub_date_str = item.get("publish_date", "")
    if pub_date_str:
        try:
            pub_date = datetime.fromisoformat(pub_date_str.replace("Z", "+00:00"))
            now = datetime.now(pub_date.tzinfo) if pub_date.tzinfo else datetime.now()
            hours_old = (now - pub_date).total_seconds() / 3600
            if hours_old <= 24:
                score += 25
            elif hours_old <= 48:
                score += 20
            elif hours_old <= 72:
                score += 15
            elif hours_old <= 168:  # 7天
                score += 10
            else:
                score += 5
        except (ValueError, TypeError):
            score += 5
    else:
        score += 5
    
    # 独特性/稀缺性 (是否为独家/首发)
    if item.get("is_exclusive", False):
        score += 25
    elif item.get("is_first_report", False):
        score += 20
    else:
        score += 8
    
    # 可操作性 (是否包含数据/明确结论)
    has_data = item.get("has_quantitative_data", False)
    has_conclusion = item.get("has_clear_conclusion", False)
    if has_data and has_conclusion:
        score += 25
    elif has_data:
        score += 18
    elif has_conclusion:
        score += 12
    else:
        score += 5
    
    # 内容深度 (字数/详细程度)
    content_length = item.get("content_length", 0)
    if content_length >= 3000:
        score += 25
    elif content_length >= 1500:
        score += 18
    elif content_length >= 500:
        score += 12
    else:
        score += 5
    
    return min(score, 100)


# ============================================================
# 综合打分与排序
# ============================================================

def calculate_composite_score(item: Dict, weights: Dict) -> Dict:
    """
    计算单条信息的综合得分

    Returns:
        包含各维度分数和综合得分的字典
    """
    scores = {
        "geo_frequency": score_geo_frequency(item),
        "source_authority": score_source_authority(item),
        "platform_exposure": score_platform_exposure(item),
        "target_alignment": score_target_alignment(item),
        "info_value": score_info_value(item)
    }
    
    # 加权综合分
    composite = sum(scores[dim] * weights.get(dim, DEFAULT_WEIGHTS[dim]) for dim in scores)
    
    # 交叉验证加成: 多个独立来源报道同一事件
    cross_validation_count = item.get("cross_validation_count", 0)
    if cross_validation_count >= 3:
        composite = min(composite * 1.10, 100)
    elif cross_validation_count >= 2:
        composite = min(composite * 1.05, 100)
    
    return {
        "item_id": item.get("id", ""),
        "title": item.get("title", ""),
        "dimension_scores": scores,
        "composite_score": round(composite, 2),
        "confidence_level": _get_confidence_level(composite),
        "cross_validated": cross_validation_count >= 2,
        "scoring_timestamp": datetime.now().isoformat()
    }


def _get_confidence_level(score: float) -> str:
    """将分数映射为置信度等级"""
    if score >= 85:
        return "极高可信"
    elif score >= 70:
        return "高可信"
    elif score >= 50:
        return "中等可信"
    elif score >= 30:
        return "低可信"
    else:
        return "存疑"


def batch_score_and_rank(items: List[Dict], weights: Optional[Dict] = None) -> List[Dict]:
    """
    批量打分并排序
    
    Args:
        items: 待打分的信息列表
        weights: 自定义权重 (可选)
    
    Returns:
        按综合分降序排列的打分结果
    """
    w = weights if weights else DEFAULT_WEIGHTS
    
    # 权重归一化
    total_w = sum(w.values())
    if abs(total_w - 1.0) > 0.01:
        w = {k: v / total_w for k, v in w.items()}
    
    results = []
    for item in items:
        scored = calculate_composite_score(item, w)
        scored["original_data"] = item
        results.append(scored)
    
    # 按综合分降序排列
    results.sort(key=lambda x: x["composite_score"], reverse=True)
    
    # 添加排名
    for rank, result in enumerate(results, 1):
        result["rank"] = rank
    
    return results


# ============================================================
# 主入口
# ============================================================

def main():
    parser = argparse.ArgumentParser(description="信息来源打分引擎")
    parser.add_argument("--input", required=True, help="输入JSON文件路径")
    parser.add_argument("--weights", default=None, help="自定义权重JSON文件路径")
    parser.add_argument("--output", default=None, help="输出JSON文件路径")
    args = parser.parse_args()
    
    # 读取输入
    with open(args.input, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    items = data if isinstance(data, list) else data.get("items", [])
    
    # 读取权重
    weights = None
    if args.weights:
        with open(args.weights, "r", encoding="utf-8") as f:
            weights = json.load(f)
    
    # 执行打分
    results = batch_score_and_rank(items, weights)
    
    output = {
        "scoring_time": datetime.now().isoformat(),
        "total_items": len(results),
        "weights_used": weights or DEFAULT_WEIGHTS,
        "results": results,
        "summary": {
            "avg_score": round(sum(r["composite_score"] for r in results) / len(results), 2) if results else 0,
            "high_confidence_count": sum(1 for r in results if r["composite_score"] >= 70),
            "low_confidence_count": sum(1 for r in results if r["composite_score"] < 30)
        }
    }
    
    # 输出结果
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(output, f, ensure_ascii=False, indent=2)
        print(f"打分结果已保存到: {args.output}")
    else:
        print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
