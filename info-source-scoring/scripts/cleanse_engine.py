#!/usr/bin/env python3
"""
信息来源清洗引擎 (Info Source Cleansing Engine)

对采集到的云厂商情报数据进行清洗、去重、交叉验证、标准化处理。

使用方式:
    python3 cleanse_engine.py --input <raw_json> [--output <cleaned_json>]

处理流程:
    1. 格式标准化 → 2. 去重 → 3. 交叉验证 → 4. 字段补全 → 5. 输出清洗后数据
"""

import json
import sys
import re
import hashlib
import argparse
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from difflib import SequenceMatcher


# ============================================================
# 来源标准化映射
# ============================================================
SOURCE_NORMALIZATION = {
    # 云厂商官方
    "aliyun": "阿里云", "alicloud": "阿里云", "alibaba cloud": "阿里云", "阿里": "阿里云",
    "volcengine": "火山引擎", "volcano engine": "火山引擎", "字节云": "火山引擎",
    "baidu cloud": "百度智能云", "百度云": "百度智能云", "baidu ai cloud": "百度智能云",
    "tencent cloud": "腾讯云", "tencentcloud": "腾讯云",
    "huawei cloud": "华为云", "huaweicloud": "华为云",
    "amazon web services": "AWS", "amazon aws": "AWS",
    "microsoft azure": "Azure", "ms azure": "Azure",
    "google cloud platform": "Google Cloud", "gcp": "Google Cloud", "谷歌云": "Google Cloud",
    
    # 媒体来源
    "36kr": "36氪", "36氪": "36氪",
    "huxiu": "虎嗅", "虎嗅网": "虎嗅",
    "tmtpost": "钛媒体",
    "geekpark": "极客公园",
    "techcrunch": "TechCrunch",
    "theverge": "The Verge", "the verge": "The Verge",
    "reuters": "Reuters", "路透社": "Reuters",
    "bloomberg": "Bloomberg", "彭博": "Bloomberg",
}

# 厂商识别关键词
VENDOR_KEYWORDS = {
    "阿里云": ["阿里云", "aliyun", "alicloud", "通义千问", "qwen", "阿里巴巴云", "alibaba cloud"],
    "火山引擎": ["火山引擎", "volcengine", "豆包", "doubao", "字节跳动云"],
    "百度智能云": ["百度智能云", "百度云", "文心一言", "ernie", "baidu cloud"],
    "腾讯云": ["腾讯云", "tencent cloud", "混元", "hunyuan"],
    "华为云": ["华为云", "huawei cloud", "盘古", "pangu"],
    "AWS": ["aws", "amazon web services", "bedrock", "sagemaker"],
    "Azure": ["azure", "微软云", "microsoft azure", "copilot"],
    "Google Cloud": ["google cloud", "gcp", "gemini", "vertex ai", "谷歌云"],
}

# 内容类型识别关键词
CONTENT_TYPE_KEYWORDS = {
    "战略发布": ["战略", "策略", "布局", "路线图", "roadmap", "愿景", "vision"],
    "产品发布": ["发布", "推出", "上线", "launch", "release", "新品", "新功能", "升级"],
    "价格调整": ["价格", "降价", "涨价", "免费", "pricing", "定价", "成本", "费用"],
    "市场份额": ["市场份额", "market share", "排名", "ranking", "占比", "份额"],
    "财报数据": ["财报", "营收", "revenue", "利润", "profit", "财务", "业绩", "季度"],
    "技术突破": ["技术", "突破", "benchmark", "性能", "模型", "算法", "创新"],
    "生态合作": ["合作", "生态", "伙伴", "partner", "联盟", "ecosystem"],
    "人事变动": ["任命", "离职", "加入", "CTO", "CEO", "VP", "高管"],
    "行业报告": ["报告", "研究", "白皮书", "report", "analysis", "分析"],
    "政策解读": ["政策", "监管", "合规", "法规", "regulation", "policy"],
}


# ============================================================
# 清洗函数
# ============================================================

def normalize_text(text: str) -> str:
    """文本标准化: 去除多余空白、统一标点、去除HTML标签"""
    if not text:
        return ""
    # 去除HTML标签
    text = re.sub(r"<[^>]+>", "", text)
    # 统一空白字符
    text = re.sub(r"\s+", " ", text).strip()
    # 去除零宽字符
    text = re.sub(r"[\u200b\u200c\u200d\ufeff]", "", text)
    return text


def normalize_source(source: str) -> str:
    """来源名称标准化"""
    if not source:
        return "未知来源"
    lower = source.lower().strip()
    for key, normalized in SOURCE_NORMALIZATION.items():
        if key in lower:
            return normalized
    return source.strip()


def extract_vendors(text: str) -> List[str]:
    """从文本中提取涉及的云厂商"""
    vendors = []
    lower_text = text.lower()
    for vendor, keywords in VENDOR_KEYWORDS.items():
        for kw in keywords:
            if kw.lower() in lower_text:
                vendors.append(vendor)
                break
    return vendors


def classify_content_type(text: str) -> str:
    """自动分类内容类型"""
    lower_text = text.lower()
    type_scores = {}
    for ctype, keywords in CONTENT_TYPE_KEYWORDS.items():
        score = sum(1 for kw in keywords if kw.lower() in lower_text)
        if score > 0:
            type_scores[ctype] = score
    
    if type_scores:
        return max(type_scores, key=type_scores.get)
    return "其他"


def compute_content_fingerprint(title: str, content: str = "") -> str:
    """
    计算内容指纹用于去重。
    使用标题 + 内容前200字的哈希。
    """
    text = normalize_text(title) + normalize_text(content[:200])
    # 移除所有非字母数字中文字符用于比较
    text = re.sub(r"[^\w\u4e00-\u9fff]", "", text.lower())
    return hashlib.md5(text.encode("utf-8")).hexdigest()


def similarity_score(text1: str, text2: str) -> float:
    """计算两段文本的相似度 (0-1)"""
    if not text1 or not text2:
        return 0.0
    return SequenceMatcher(None, text1[:500], text2[:500]).ratio()


def deduplicate(items: List[Dict], threshold: float = 0.75) -> Tuple[List[Dict], List[Dict]]:
    """
    基于内容指纹和相似度的去重。
    
    Returns:
        (去重后的列表, 被去除的重复项列表)
    """
    seen_fingerprints = {}
    unique = []
    duplicates = []
    
    for item in items:
        fp = compute_content_fingerprint(
            item.get("title", ""),
            item.get("content", "")
        )
        
        if fp in seen_fingerprints:
            # 完全重复
            existing = seen_fingerprints[fp]
            # 保留来源更权威的那个
            item["duplicate_of"] = existing.get("id", "")
            item["duplicate_reason"] = "fingerprint_match"
            duplicates.append(item)
            
            # 更新交叉验证计数
            existing["cross_validation_count"] = existing.get("cross_validation_count", 1) + 1
            if item.get("source_name"):
                sources = existing.get("cross_validation_sources", [])
                sources.append(item["source_name"])
                existing["cross_validation_sources"] = sources
            continue
        
        # 检查相似度去重
        is_dup = False
        for existing in unique:
            sim = similarity_score(
                item.get("title", "") + item.get("content", "")[:200],
                existing.get("title", "") + existing.get("content", "")[:200]
            )
            if sim >= threshold:
                item["duplicate_of"] = existing.get("id", "")
                item["duplicate_reason"] = f"similarity_{sim:.2f}"
                duplicates.append(item)
                existing["cross_validation_count"] = existing.get("cross_validation_count", 1) + 1
                if item.get("source_name"):
                    sources = existing.get("cross_validation_sources", [])
                    sources.append(item["source_name"])
                    existing["cross_validation_sources"] = sources
                is_dup = True
                break
        
        if not is_dup:
            seen_fingerprints[fp] = item
            item["cross_validation_count"] = item.get("cross_validation_count", 1)
            unique.append(item)
    
    return unique, duplicates


def validate_item(item: Dict) -> Dict:
    """
    验证和补全单条数据的必要字段。
    
    Returns:
        补全后的数据项 + validation_issues 字段
    """
    issues = []
    
    # 必要字段检查
    if not item.get("title"):
        issues.append("missing_title")
    
    if not item.get("source_name") and not item.get("source_url"):
        issues.append("missing_source")
    
    if not item.get("publish_date"):
        issues.append("missing_date")
    
    # 标准化处理
    item["title"] = normalize_text(item.get("title", ""))
    item["content"] = normalize_text(item.get("content", ""))
    item["source_name"] = normalize_source(item.get("source_name", ""))
    
    # 自动提取厂商
    if not item.get("mentioned_vendors"):
        full_text = item.get("title", "") + " " + item.get("content", "")
        item["mentioned_vendors"] = extract_vendors(full_text)
    
    # 自动分类内容类型
    if not item.get("content_type"):
        full_text = item.get("title", "") + " " + item.get("content", "")
        item["content_type"] = classify_content_type(full_text)
    
    # 内容长度
    item["content_length"] = len(item.get("content", ""))
    
    # 判断是否包含定量数据
    if not item.get("has_quantitative_data"):
        content = item.get("content", "")
        has_numbers = bool(re.search(r"\d+\.?\d*\s*[%亿万美元元]", content))
        item["has_quantitative_data"] = has_numbers
    
    # 判断是否有明确结论
    if not item.get("has_clear_conclusion"):
        content = item.get("content", "")
        conclusion_keywords = ["结论", "总结", "意味着", "表明", "说明", "预计", "预测", "认为"]
        item["has_clear_conclusion"] = any(kw in content for kw in conclusion_keywords)
    
    item["validation_issues"] = issues
    item["is_valid"] = len(issues) == 0
    
    return item


def cross_validate(items: List[Dict]) -> List[Dict]:
    """
    交叉验证：检查同一事件是否被多个独立来源报道。
    对于已通过去重合并的条目，此处补充验证标记。
    """
    for item in items:
        cv_count = item.get("cross_validation_count", 1)
        cv_sources = item.get("cross_validation_sources", [])
        
        # 检查交叉验证来源的多样性（不同层级的来源数）
        unique_source_types = set()
        for src in cv_sources + [item.get("source_name", "")]:
            for tier_key, tier_info in [
                ("T1", ["官网", "IDC", "Gartner", "白皮书", "财报", "大会", "发布会"]),
                ("T2", ["36氪", "虎嗅", "钛媒体", "Reuters", "Bloomberg", "TechCrunch"]),
                ("T3", ["公众号", "知乎", "GitHub", "LinkedIn"]),
                ("T4", ["微博", "抖音", "B站", "小红书"]),
            ]:
                if any(kw in src for kw in tier_info):
                    unique_source_types.add(tier_key)
                    break
        
        item["cross_validation_diversity"] = len(unique_source_types)
        item["cross_validation_reliable"] = cv_count >= 2 and len(unique_source_types) >= 2
    
    return items


# ============================================================
# 主清洗流程
# ============================================================

def cleanse_pipeline(raw_items: List[Dict], dedup_threshold: float = 0.75) -> Dict:
    """
    完整清洗管线
    
    Returns:
        {
            "cleaned_items": [...],
            "duplicates": [...],
            "stats": {...}
        }
    """
    stats = {
        "input_count": len(raw_items),
        "cleansing_start": datetime.now().isoformat()
    }
    
    # Step 1: 验证与标准化
    validated = [validate_item(item) for item in raw_items]
    valid_items = [i for i in validated if i["is_valid"]]
    invalid_items = [i for i in validated if not i["is_valid"]]
    stats["valid_count"] = len(valid_items)
    stats["invalid_count"] = len(invalid_items)
    
    # Step 2: 去重
    unique_items, duplicates = deduplicate(valid_items, dedup_threshold)
    stats["unique_count"] = len(unique_items)
    stats["duplicate_count"] = len(duplicates)
    
    # Step 3: 交叉验证
    cross_validated = cross_validate(unique_items)
    stats["cross_validated_count"] = sum(
        1 for i in cross_validated if i.get("cross_validation_reliable", False)
    )
    
    stats["cleansing_end"] = datetime.now().isoformat()
    
    return {
        "cleaned_items": cross_validated,
        "duplicates": duplicates,
        "invalid_items": invalid_items,
        "stats": stats
    }


# ============================================================
# 主入口
# ============================================================

def main():
    parser = argparse.ArgumentParser(description="信息来源清洗引擎")
    parser.add_argument("--input", required=True, help="输入原始JSON文件路径")
    parser.add_argument("--output", default=None, help="输出清洗后JSON文件路径")
    parser.add_argument("--threshold", type=float, default=0.75, help="去重相似度阈值 (0-1)")
    args = parser.parse_args()
    
    with open(args.input, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    items = data if isinstance(data, list) else data.get("items", [])
    
    result = cleanse_pipeline(items, args.threshold)
    
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"清洗完成: {result['stats']}")
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
