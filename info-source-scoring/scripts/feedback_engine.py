#!/usr/bin/env python3
"""
用户反馈学习引擎 (User Feedback Learning Engine)

基于用户的 highlight / delete 反馈，动态调整打分权重因子，
持续优化信息筛选机制使其更贴合使用者目标。

使用方式:
    # 记录反馈
    python3 feedback_engine.py record --item-id <id> --action <highlight|delete> [--reason <reason>] --feedback-db <path>
    
    # 基于反馈调整权重
    python3 feedback_engine.py adjust --feedback-db <path> --weights <weights_json> --output <new_weights_json>
    
    # 查看反馈统计
    python3 feedback_engine.py stats --feedback-db <path>

核心机制:
    1. 收集用户对信息的 highlight(认可) 和 delete(否决) 反馈
    2. 分析被 highlight / delete 的信息在各评分维度上的分布特征
    3. 通过梯度方向调整各维度权重 —— 使高分维度对 highlight 项的影响增大，
       使高分维度对 delete 项的影响减小
    4. 设定学习率和权重边界防止过拟合
"""

import json
import sys
import argparse
import os
from datetime import datetime
from typing import Dict, List, Optional
from collections import defaultdict
import math


# ============================================================
# 反馈类型定义
# ============================================================

FEEDBACK_ACTIONS = {
    "highlight": {
        "label": "标记重要",
        "direction": 1,  # 正向：应该被排更高
        "reasons": [
            "信息有价值", "数据准确", "来源可靠",
            "与目标高度相关", "独家信息", "战略参考价值高"
        ]
    },
    "delete": {
        "label": "删除/忽略",
        "direction": -1,  # 负向：应该被排更低
        "reasons": [
            "信息不真实", "信息无价值", "信息过时",
            "来源不可靠", "与目标无关", "重复内容",
            "营销软文", "标题党", "数据失实"
        ]
    }
}

# ============================================================
# 学习参数配置
# ============================================================

LEARNING_CONFIG = {
    "learning_rate": 0.05,          # 基础学习率
    "min_weight": 0.05,             # 权重下限
    "max_weight": 0.50,             # 权重上限
    "decay_factor": 0.95,           # 时间衰减因子 (越旧的反馈影响越小)
    "min_feedback_for_adjust": 5,   # 触发权重调整的最小反馈数
    "confidence_threshold": 0.6,    # 调整置信度阈值
    "momentum": 0.8,                # 动量因子 (避免震荡)
}


# ============================================================
# 反馈存储
# ============================================================

def load_feedback_db(db_path: str) -> Dict:
    """加载反馈数据库"""
    if os.path.exists(db_path):
        with open(db_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "feedbacks": [],
        "weight_history": [],
        "source_blacklist": [],
        "source_whitelist": [],
        "created_at": datetime.now().isoformat(),
        "last_updated": datetime.now().isoformat()
    }


def save_feedback_db(db: Dict, db_path: str) -> None:
    """保存反馈数据库"""
    db["last_updated"] = datetime.now().isoformat()
    os.makedirs(os.path.dirname(db_path) if os.path.dirname(db_path) else ".", exist_ok=True)
    with open(db_path, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=2)


def record_feedback(
    db: Dict,
    item_id: str,
    action: str,
    reason: str = "",
    item_scores: Optional[Dict] = None,
    item_metadata: Optional[Dict] = None
) -> Dict:
    """
    记录一条用户反馈
    
    Args:
        db: 反馈数据库
        item_id: 信息条目ID
        action: "highlight" 或 "delete"
        reason: 反馈原因
        item_scores: 该条目的各维度评分 (用于后续学习)
        item_metadata: 该条目的元数据
    
    Returns:
        更新后的反馈数据库
    """
    if action not in FEEDBACK_ACTIONS:
        raise ValueError(f"无效的反馈动作: {action}，支持: {list(FEEDBACK_ACTIONS.keys())}")
    
    feedback_entry = {
        "id": f"fb_{len(db['feedbacks']) + 1}_{datetime.now().strftime('%Y%m%d%H%M%S')}",
        "item_id": item_id,
        "action": action,
        "reason": reason,
        "direction": FEEDBACK_ACTIONS[action]["direction"],
        "timestamp": datetime.now().isoformat(),
        "dimension_scores": item_scores or {},
        "metadata": item_metadata or {}
    }
    
    db["feedbacks"].append(feedback_entry)
    
    # 自动维护来源黑白名单
    source = (item_metadata or {}).get("source_name", "")
    if source:
        _update_source_lists(db, source, action)
    
    return db


def _update_source_lists(db: Dict, source: str, action: str) -> None:
    """
    根据反馈动态维护来源黑白名单。
    连续3次 delete 同一来源 → 加入黑名单
    连续3次 highlight 同一来源 → 加入白名单
    """
    source_stats = defaultdict(lambda: {"highlight": 0, "delete": 0})
    for fb in db["feedbacks"]:
        src = fb.get("metadata", {}).get("source_name", "")
        if src:
            source_stats[src][fb["action"]] += 1
    
    stats = source_stats[source]
    
    if stats["delete"] >= 3 and stats["delete"] > stats["highlight"] * 2:
        if source not in db["source_blacklist"]:
            db["source_blacklist"].append(source)
            # 从白名单移除
            if source in db["source_whitelist"]:
                db["source_whitelist"].remove(source)
    
    elif stats["highlight"] >= 3 and stats["highlight"] > stats["delete"] * 2:
        if source not in db["source_whitelist"]:
            db["source_whitelist"].append(source)
            # 从黑名单移除
            if source in db["source_blacklist"]:
                db["source_blacklist"].remove(source)


# ============================================================
# 权重动态调整算法
# ============================================================

def compute_weight_adjustments(db: Dict, current_weights: Dict) -> Dict:
    """
    基于用户反馈计算权重调整方向和幅度
    
    核心思路:
    - 对于 highlight 的条目：哪些维度得分高 → 这些维度对结果的贡献应该增大
    - 对于 delete 的条目：哪些维度得分高 → 这些维度的权重可能过高需要降低
    - 综合两个方向得到梯度，按学习率调整
    
    Returns:
        {
            "new_weights": {...},
            "adjustments": {...},
            "confidence": float,
            "analysis": str
        }
    """
    feedbacks = db.get("feedbacks", [])
    
    if len(feedbacks) < LEARNING_CONFIG["min_feedback_for_adjust"]:
        return {
            "new_weights": current_weights,
            "adjustments": {},
            "confidence": 0,
            "analysis": f"反馈数量不足 ({len(feedbacks)}/{LEARNING_CONFIG['min_feedback_for_adjust']})，暂不调整权重"
        }
    
    dimensions = list(current_weights.keys())
    
    # 计算各维度的梯度
    gradients = {dim: 0.0 for dim in dimensions}
    valid_feedbacks = 0
    
    for i, fb in enumerate(feedbacks):
        scores = fb.get("dimension_scores", {})
        if not scores:
            continue
        
        valid_feedbacks += 1
        direction = fb["direction"]  # +1 for highlight, -1 for delete
        
        # 时间衰减：越新的反馈权重越大
        age = len(feedbacks) - i - 1
        time_weight = LEARNING_CONFIG["decay_factor"] ** age
        
        # 计算该条反馈对各维度的梯度贡献
        avg_score = sum(scores.get(dim, 50) for dim in dimensions) / len(dimensions)
        
        for dim in dimensions:
            dim_score = scores.get(dim, 50)
            # 偏差：该维度得分相对平均分的偏离程度
            deviation = (dim_score - avg_score) / 100
            # 梯度 = 方向 × 偏差 × 时间权重
            gradients[dim] += direction * deviation * time_weight
    
    if valid_feedbacks == 0:
        return {
            "new_weights": current_weights,
            "adjustments": {},
            "confidence": 0,
            "analysis": "无有效反馈数据（缺少维度评分），暂不调整权重"
        }
    
    # 归一化梯度
    max_grad = max(abs(g) for g in gradients.values()) if any(gradients.values()) else 1
    if max_grad > 0:
        gradients = {dim: g / max_grad for dim, g in gradients.items()}
    
    # 应用学习率
    lr = LEARNING_CONFIG["learning_rate"]
    adjustments = {}
    new_weights = {}
    
    for dim in dimensions:
        adj = lr * gradients[dim]
        new_w = current_weights[dim] + adj
        # 约束权重范围
        new_w = max(LEARNING_CONFIG["min_weight"], min(LEARNING_CONFIG["max_weight"], new_w))
        adjustments[dim] = round(adj, 6)
        new_weights[dim] = new_w
    
    # 权重归一化（确保总和为1）
    total = sum(new_weights.values())
    new_weights = {dim: round(w / total, 6) for dim, w in new_weights.items()}
    
    # 计算调整置信度
    confidence = min(valid_feedbacks / 20, 1.0)  # 20条反馈达到满置信
    
    # 生成分析
    analysis_parts = []
    for dim in dimensions:
        if adjustments[dim] > 0.005:
            analysis_parts.append(f"↑ {dim}: 用户倾向于认可此维度高分的内容")
        elif adjustments[dim] < -0.005:
            analysis_parts.append(f"↓ {dim}: 用户倾向于否决此维度高分的内容")
    
    analysis = "权重调整分析:\n" + "\n".join(analysis_parts) if analysis_parts else "权重变化不显著"
    
    return {
        "new_weights": new_weights,
        "adjustments": adjustments,
        "confidence": round(confidence, 4),
        "analysis": analysis,
        "valid_feedbacks": valid_feedbacks,
        "total_feedbacks": len(feedbacks)
    }


def apply_weight_adjustment(db: Dict, current_weights: Dict) -> Dict:
    """
    执行权重调整并记录历史
    
    Returns:
        调整后的权重
    """
    result = compute_weight_adjustments(db, current_weights)
    
    if result["confidence"] >= LEARNING_CONFIG["confidence_threshold"]:
        # 记录权重变化历史
        history_entry = {
            "timestamp": datetime.now().isoformat(),
            "old_weights": current_weights,
            "new_weights": result["new_weights"],
            "adjustments": result["adjustments"],
            "confidence": result["confidence"],
            "feedback_count": result.get("total_feedbacks", 0),
            "analysis": result["analysis"]
        }
        db["weight_history"].append(history_entry)
        
        return result["new_weights"]
    else:
        return current_weights


def rescore_items(items: List[Dict], new_weights: Dict, source_blacklist: List[str] = None,
                  source_whitelist: List[str] = None) -> List[Dict]:
    """
    使用调整后的权重对信息重新评分
    
    同时应用来源黑白名单的加减分
    """
    # 导入打分引擎
    script_dir = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, script_dir)
    from score_engine import batch_score_and_rank
    
    results = batch_score_and_rank(items, new_weights)
    
    # 应用黑白名单修正
    blacklist = source_blacklist or []
    whitelist = source_whitelist or []
    
    for result in results:
        source = result.get("original_data", {}).get("source_name", "")
        if source in blacklist:
            result["composite_score"] = max(0, result["composite_score"] * 0.5)
            result["blacklisted"] = True
        elif source in whitelist:
            result["composite_score"] = min(100, result["composite_score"] * 1.1)
            result["whitelisted"] = True
    
    # 重新排序
    results.sort(key=lambda x: x["composite_score"], reverse=True)
    for rank, result in enumerate(results, 1):
        result["rank"] = rank
    
    return results


# ============================================================
# 反馈统计
# ============================================================

def generate_feedback_stats(db: Dict) -> Dict:
    """生成反馈统计报告"""
    feedbacks = db.get("feedbacks", [])
    
    if not feedbacks:
        return {"message": "暂无反馈数据"}
    
    stats = {
        "total_feedbacks": len(feedbacks),
        "highlight_count": sum(1 for fb in feedbacks if fb["action"] == "highlight"),
        "delete_count": sum(1 for fb in feedbacks if fb["action"] == "delete"),
        "source_blacklist": db.get("source_blacklist", []),
        "source_whitelist": db.get("source_whitelist", []),
        "weight_adjustments_count": len(db.get("weight_history", [])),
    }
    
    # 反馈原因分布
    reason_counts = defaultdict(int)
    for fb in feedbacks:
        reason = fb.get("reason", "未指定")
        reason_counts[reason] += 1
    stats["reason_distribution"] = dict(sorted(reason_counts.items(), key=lambda x: -x[1]))
    
    # 来源反馈分布
    source_feedback = defaultdict(lambda: {"highlight": 0, "delete": 0})
    for fb in feedbacks:
        source = fb.get("metadata", {}).get("source_name", "未知")
        source_feedback[source][fb["action"]] += 1
    stats["source_feedback_distribution"] = dict(source_feedback)
    
    # 最新权重调整
    weight_history = db.get("weight_history", [])
    if weight_history:
        latest = weight_history[-1]
        stats["latest_weight_adjustment"] = {
            "timestamp": latest["timestamp"],
            "weights": latest["new_weights"],
            "confidence": latest["confidence"],
            "analysis": latest["analysis"]
        }
    
    return stats


# ============================================================
# 主入口
# ============================================================

def main():
    parser = argparse.ArgumentParser(description="用户反馈学习引擎")
    subparsers = parser.add_subparsers(dest="command", help="可用命令")
    
    # record 子命令
    record_parser = subparsers.add_parser("record", help="记录用户反馈")
    record_parser.add_argument("--item-id", required=True, help="信息条目ID")
    record_parser.add_argument("--action", required=True, choices=["highlight", "delete"], help="反馈动作")
    record_parser.add_argument("--reason", default="", help="反馈原因")
    record_parser.add_argument("--scores", default=None, help="条目各维度评分JSON")
    record_parser.add_argument("--metadata", default=None, help="条目元数据JSON")
    record_parser.add_argument("--feedback-db", required=True, help="反馈数据库路径")
    
    # adjust 子命令
    adjust_parser = subparsers.add_parser("adjust", help="基于反馈调整权重")
    adjust_parser.add_argument("--feedback-db", required=True, help="反馈数据库路径")
    adjust_parser.add_argument("--weights", required=True, help="当前权重JSON文件路径")
    adjust_parser.add_argument("--output", required=True, help="输出新权重JSON文件路径")
    
    # stats 子命令
    stats_parser = subparsers.add_parser("stats", help="查看反馈统计")
    stats_parser.add_argument("--feedback-db", required=True, help="反馈数据库路径")
    
    args = parser.parse_args()
    
    if args.command == "record":
        db = load_feedback_db(args.feedback_db)
        scores = json.loads(args.scores) if args.scores else None
        metadata = json.loads(args.metadata) if args.metadata else None
        record_feedback(db, args.item_id, args.action, args.reason, scores, metadata)
        save_feedback_db(db, args.feedback_db)
        print(f"反馈已记录: {args.action} -> {args.item_id}")
    
    elif args.command == "adjust":
        db = load_feedback_db(args.feedback_db)
        with open(args.weights, "r", encoding="utf-8") as f:
            current_weights = json.load(f)
        
        result = compute_weight_adjustments(db, current_weights)
        new_weights = apply_weight_adjustment(db, current_weights)
        save_feedback_db(db, args.feedback_db)
        
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(new_weights, f, ensure_ascii=False, indent=2)
        
        print(f"权重调整完成:")
        print(f"  置信度: {result['confidence']}")
        print(f"  分析: {result['analysis']}")
        print(f"  新权重已保存到: {args.output}")
    
    elif args.command == "stats":
        db = load_feedback_db(args.feedback_db)
        stats = generate_feedback_stats(db)
        print(json.dumps(stats, ensure_ascii=False, indent=2))
    
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
