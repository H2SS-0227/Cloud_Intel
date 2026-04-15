"""
种子数据模块
将原有的前端内置数据导入数据库
"""
import json
from datetime import datetime

NEWS_SEED = [
    {
        "id": "news_20260409_001",
        "title": "阿里百度腾讯集体加入AI算力涨价潮，云计算终结近20年降价史",
        "content": "4月9日腾讯云宣布自5月9日起对AI算力、容器服务TKE、弹性MapReduce等产品统一上调5%。此前阿里云涨幅5%-34%、百度智能云5%-30%，标志着云计算行业近20年只降不升周期正式终结，算力从普惠资源转为战略物资。",
        "source_name": "界面新闻", "source_type": "财经媒体",
        "publish_date": "2026-04-09T09:00:00+08:00",
        "mentioned_vendors": ["阿里云", "百度智能云", "腾讯云"],
        "content_type": "价格调整",
        "platform_count": 8, "social_interactions": 15200,
        "spread_speed_24h": 35, "keyword_relevance": 0.95,
        "has_quantitative_data": True, "has_clear_conclusion": True,
        "keyword_heat": 88, "search_engine_coverage": 0.9,
        "search_index_count": 85,
        "tags": ["涨价", "AI算力", "行业变局"]
    },
    {
        "id": "news_20260410_001",
        "title": "阿里云一周连推三款Qwen模型：通用推理、端侧部署、200万Token长文档",
        "content": "阿里在4月第一周连续发布Qwen-Max新一代（数学推理/代码增强）、多模态轻量版（移动端部署）、长文档处理模型（上下文200万Token），API定价大幅下降至与GPT-4o对齐水平，核心策略是API最便宜。",
        "source_name": "CSDN", "source_type": "技术媒体",
        "publish_date": "2026-04-10T10:00:00+08:00",
        "mentioned_vendors": ["阿里云"], "content_type": "产品发布",
        "platform_count": 6, "social_interactions": 8900,
        "spread_speed_24h": 22, "keyword_relevance": 0.88,
        "has_quantitative_data": True, "has_clear_conclusion": True,
        "keyword_heat": 82, "search_engine_coverage": 0.85,
        "search_index_count": 72, "tags": ["Qwen", "大模型", "产品发布"]
    },
    {
        "id": "news_20260402_001",
        "title": "豆包大模型日均Token使用量突破120万亿，三个月翻番",
        "content": "4月2日火山引擎AI创新巡展武汉站披露，豆包大模型日均Token使用量已从60万亿飙升至120万亿。同时发布Seedance 2.0 API公测版。火山引擎总裁谭待称AI马拉松才跑完第一公里。",
        "source_name": "36氪", "source_type": "科技媒体",
        "publish_date": "2026-04-02T14:00:00+08:00",
        "mentioned_vendors": ["火山引擎"], "content_type": "技术突破",
        "platform_count": 5, "social_interactions": 12000,
        "spread_speed_24h": 28, "keyword_relevance": 0.90,
        "has_quantitative_data": True, "has_clear_conclusion": True,
        "keyword_heat": 85, "search_engine_coverage": 0.8,
        "search_index_count": 65, "tags": ["豆包", "Token", "火山引擎"]
    },
    {
        "id": "news_20260409_002",
        "title": "AWS AI服务年化营收突破150亿美元，CEO首次公开AI营收数据",
        "content": "4月9日Amazon CEO Andy Jassy在年度股东信中首度公布：AWS AI服务Q1年化营收突破150亿美元，约占AWS 1420亿美元营收的10%。自研芯片业务翻倍至200亿美元。",
        "source_name": "Amazon Press", "source_type": "官方新闻稿",
        "publish_date": "2026-04-09T08:00:00+08:00",
        "mentioned_vendors": ["AWS"], "content_type": "财报数据",
        "is_primary_source": True,
        "platform_count": 10, "social_interactions": 25000,
        "spread_speed_24h": 45, "keyword_relevance": 0.85,
        "has_quantitative_data": True, "has_clear_conclusion": True,
        "keyword_heat": 90, "search_engine_coverage": 0.95,
        "search_index_count": 120, "tags": ["AWS", "财报", "AI营收"]
    },
    {
        "id": "news_20260411_001",
        "title": "火山引擎发布豆包语音模型创业者加速计划",
        "content": "火山引擎正式发布面向初创企业的语音模型加速计划，提供语音合成、声音复刻和语音识别等大模型资源支持。同时字节上线全双工语音模型，端到端延迟约150ms。",
        "source_name": "新浪AI", "source_type": "科技媒体",
        "publish_date": "2026-04-11T11:00:00+08:00",
        "mentioned_vendors": ["火山引擎"], "content_type": "生态合作",
        "platform_count": 4, "social_interactions": 5600,
        "spread_speed_24h": 12, "keyword_relevance": 0.80,
        "has_quantitative_data": True, "has_clear_conclusion": False,
        "keyword_heat": 68, "search_engine_coverage": 0.65,
        "search_index_count": 38, "tags": ["语音模型", "豆包"]
    },
    {
        "id": "news_20260413_001",
        "title": "腾讯云混元3.0定档4月发布，深度整合微信生态",
        "content": "据财新报道，腾讯新一代大模型混元3.0正在内部测试，计划4月推出。不做最强模型做最好用的模型：深度整合企业微信/微信客服/公众号，专注工程化稳定性，开放私有化部署方案面向金融、医疗、政务。",
        "source_name": "财新周刊", "source_type": "财经媒体",
        "publish_date": "2026-04-13T09:00:00+08:00",
        "mentioned_vendors": ["腾讯云"], "content_type": "产品发布",
        "platform_count": 7, "social_interactions": 18000,
        "spread_speed_24h": 30, "keyword_relevance": 0.92,
        "has_quantitative_data": False, "has_clear_conclusion": True,
        "keyword_heat": 78, "search_engine_coverage": 0.8,
        "search_index_count": 60, "tags": ["混元3.0", "腾讯云", "微信生态"]
    },
    {
        "id": "news_20260402_002",
        "title": "微软发布三款MAI自研AI模型，首次挑战OpenAI和Google",
        "content": "4月2日微软在MAI品牌下发布三款自研模型：MAI-Transcribe-1（语音转文字，速度快2.5倍）、MAI-Voice-1（1秒生成60秒音频）、MAI-Image-2（图像生成排行榜前三）。资本支出Q2达375亿美元。",
        "source_name": "Tech Insider", "source_type": "科技媒体",
        "publish_date": "2026-04-02T16:00:00+08:00",
        "mentioned_vendors": ["Azure"], "content_type": "产品发布",
        "platform_count": 9, "social_interactions": 20000,
        "spread_speed_24h": 40, "keyword_relevance": 0.82,
        "has_quantitative_data": True, "has_clear_conclusion": True,
        "keyword_heat": 86, "search_engine_coverage": 0.9,
        "search_index_count": 95, "tags": ["微软", "MAI", "自研模型"]
    },
    {
        "id": "news_20260414_001",
        "title": "Google发布Gemini 3重大更新，扩展多模态能力并深度集成Workspace",
        "content": "4月中旬Google宣布Gemini 3 AI模型重大更新：高级推理能力提升、视频理解增强、语音中断处理改善。深度集成Gmail/Docs/Sheets等Workspace应用，Gemini用户量已达7.5亿。",
        "source_name": "Google Blog", "source_type": "官方博客",
        "publish_date": "2026-04-14T10:00:00+08:00",
        "mentioned_vendors": ["Google Cloud"], "content_type": "产品发布",
        "is_primary_source": True,
        "platform_count": 12, "social_interactions": 30000,
        "spread_speed_24h": 50, "keyword_relevance": 0.86,
        "has_quantitative_data": True, "has_clear_conclusion": True,
        "keyword_heat": 92, "search_engine_coverage": 0.95,
        "search_index_count": 150, "tags": ["Gemini 3", "Google", "多模态"]
    },
    {
        "id": "news_20260415_001",
        "title": "阿里云AI算力产品4月18日起涨价5%-34%",
        "content": "3月18日阿里云公告4月18日起调价：平头哥真武810E等算力卡涨5%-34%，文件存储CPFS智算版涨30%。涨价源于全球AI需求爆发、核心硬件采购成本显著上涨。",
        "source_name": "阿里云官网", "source_type": "云厂商官网",
        "publish_date": "2026-04-15T08:00:00+08:00",
        "mentioned_vendors": ["阿里云"], "content_type": "价格调整",
        "is_primary_source": True, "is_verified": True,
        "platform_count": 6, "social_interactions": 8000,
        "spread_speed_24h": 18, "keyword_relevance": 0.88,
        "has_quantitative_data": True, "has_clear_conclusion": True,
        "keyword_heat": 75, "search_engine_coverage": 0.75,
        "search_index_count": 55, "tags": ["涨价", "阿里云", "算力"]
    },
    {
        "id": "news_20260413_002",
        "title": "华为云盘古大模型全尺寸开源，INSPIRE创想者大会6月举办",
        "content": "华为云CEO周跃峰宣布盘古大模型已实现全尺寸开源，多模态衍生模型即将开放。6月4-5日将在上海举办INSPIRE创想者大会，预计发布AI基础设施新品。",
        "source_name": "CSDN", "source_type": "技术媒体",
        "publish_date": "2026-04-13T14:00:00+08:00",
        "mentioned_vendors": ["华为云"], "content_type": "技术突破",
        "platform_count": 5, "social_interactions": 6800,
        "spread_speed_24h": 15, "keyword_relevance": 0.82,
        "has_quantitative_data": False, "has_clear_conclusion": True,
        "keyword_heat": 72, "search_engine_coverage": 0.7,
        "search_index_count": 48, "tags": ["盘古", "开源", "华为云"]
    },
    {
        "id": "news_20260412_001",
        "title": "百度文心大模型5.0商业化加速，ERNIE-4.5-VL开源",
        "content": "文心大模型5.0持续商业化推进。百度智能云同步开源ERNIE-4.5-VL-28B多模态模型，具备领先文档图表理解能力。百度智能云AI算力产品同步涨价5%-30%。",
        "source_name": "百度智能云", "source_type": "云厂商官网",
        "publish_date": "2026-04-12T10:00:00+08:00",
        "mentioned_vendors": ["百度智能云"], "content_type": "产品发布",
        "is_primary_source": True,
        "platform_count": 4, "social_interactions": 4500,
        "spread_speed_24h": 10, "keyword_relevance": 0.80,
        "has_quantitative_data": True, "has_clear_conclusion": False,
        "keyword_heat": 65, "search_engine_coverage": 0.6,
        "search_index_count": 35, "tags": ["文心", "ERNIE", "开源"]
    },
]

TIMELINE_SEED = [
    {"id": "evt_20260414_001", "date": "2026-04-14", "vendor": "google", "event_type": "产品升级", "importance": "critical", "title": "Gemini 3重大更新发布", "description": "Google发布Gemini 3重大更新，增强多模态推理和视频理解，集成Workspace应用，用户量达7.5亿。", "source": "Google Blog"},
    {"id": "evt_20260413_001", "date": "2026-04-13", "vendor": "tencent", "event_type": "产品发布", "importance": "critical", "title": "混元3.0定档4月发布", "description": "腾讯混元3.0定档4月推出，深度整合微信生态，专注工程化稳定性，开放私有化部署。", "source": "财新周刊"},
    {"id": "evt_20260413_002", "date": "2026-04-13", "vendor": "huawei", "event_type": "大会预告", "importance": "important", "title": "华为云INSPIRE创想者大会定档6月", "description": "华为云INSPIRE创想者大会定档6月4-5日上海。", "source": "华为云"},
    {"id": "evt_20260410_001", "date": "2026-04-10", "vendor": "alicloud", "event_type": "产品发布", "importance": "critical", "title": "阿里一周连推三款Qwen模型", "description": "阿里密集发布Qwen-Max新一代、多模态轻量版、长文档处理模型，API定价降至GPT-4o水平。", "source": "CSDN"},
    {"id": "evt_20260409_001", "date": "2026-04-09", "vendor": "tencent", "event_type": "价格调整", "importance": "critical", "title": "云计算行业集体涨价终结20年降价史", "description": "腾讯云涨5%，阿里云5%-34%，百度云5%-30%。算力从普惠资源转为战略物资。", "source": "界面新闻"},
    {"id": "evt_20260409_002", "date": "2026-04-09", "vendor": "aws", "event_type": "财报披露", "importance": "critical", "title": "AWS AI营收年化突破$150亿", "description": "Amazon CEO首度公布AWS AI服务年化营收突破$150亿，自研芯片翻倍至$200亿。", "source": "Amazon Press"},
    {"id": "evt_20260402_001", "date": "2026-04-02", "vendor": "volcengine", "event_type": "数据里程碑", "importance": "critical", "title": "豆包日均Token突破120万亿", "description": "豆包大模型日均Token从60万亿飙升至120万亿（三个月翻番）。", "source": "36氪"},
    {"id": "evt_20260402_002", "date": "2026-04-02", "vendor": "azure", "event_type": "产品发布", "importance": "critical", "title": "微软发布三款MAI自研模型", "description": "微软MAI品牌下发布MAI-Transcribe-1、MAI-Voice-1、MAI-Image-2三款模型。", "source": "Microsoft Blog"},
    {"id": "evt_20260320_001", "date": "2026-03-20", "vendor": "huawei", "event_type": "开源战略", "importance": "critical", "title": "盘古大模型全尺寸开源", "description": "华为云CEO宣布盘古大模型全尺寸开源。", "source": "CSDN"},
]

STRATEGY_SEED = [
    {"priority": "high", "title": "应对行业集体涨价潮：温和策略+价值锚定", "items": ["当前云计算行业近20年首次集体涨价，腾讯云5%涨幅为行业最温和", "建议将涨幅最小转化为营销优势，推出算力稳价承诺计划", "推出AI效果保障计划：将定价与客户业务效果挂钩", "针对中小企业推出算力补贴专项扶持"], "category": "价格策略"},
    {"priority": "high", "title": "混元3.0发布窗口：差异化定位+生态护城河", "items": ["主打生态整合最深而非性能最强", "重点展示微信生态集成案例：企业微信AI客服、公众号智能运营", "针对阿里200万Token长文档，发布混元企业级文档处理方案", "建议同步发布企业AI数据安全白皮书"], "category": "产品策略"},
    {"priority": "high", "title": "应对火山引擎Token量暴增：开发者生态反攻", "items": ["火山引擎日均Token三个月翻番至120万亿，需紧急应对", "推出混元开发者免费额度加倍计划", "加速腾讯云AI代码助手推广", "联合微信小程序社区推出AI+小程序创新大赛"], "category": "生态策略"},
    {"priority": "medium", "title": "关键时间节点发声规划（4-6月）", "items": ["4月中下旬：混元3.0正式发布，同步公布Token增长数据", "5月上旬：腾讯Q1财报季，主动释放AI业务增长数据", "5月9日涨价生效前：推出老客户锁价计划", "6月：针对华为INSPIRE大会提前策划技术开放日"], "category": "传播策略"},
]

POSITIONING_SEED = {
    "title": "腾讯云当前核心发声口径",
    "points": [
        "不做最强模型，做最好用的模型：混元3.0定档4月发布，深度整合微信生态",
        "安全可信的私有化部署：面向金融、医疗、政务等高安全行业",
        "温和涨价，品质为先：AI算力统一涨5%（行业最温和）",
        "生态整合最深：核心优势在于微信生态的不可替代性",
    ]
}


async def seed_database(db):
    """向数据库注入种子数据"""
    count = (await (await db.execute("SELECT COUNT(*) FROM cleaned_news")).fetchone())[0]
    if count > 0:
        return {"status": "already_seeded", "news_count": count}

    from app.engines.pipeline import cleanse_pipeline, score_and_rank, DEFAULT_WEIGHTS

    # 1. 清洗 + 入库
    result = cleanse_pipeline(NEWS_SEED)
    cleaned = result["cleaned_items"]

    for item in NEWS_SEED:
        await db.execute(
            "INSERT OR IGNORE INTO raw_news (id, title, content, source_name, source_type,"
            " publish_date, mentioned_vendors, content_type, is_primary_source,"
            " is_verified, search_index_count, keyword_heat, search_engine_coverage,"
            " platform_count, social_interactions, spread_speed_24h, keyword_relevance,"
            " has_quantitative_data, has_clear_conclusion, content_length, tags, raw_json)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                item["id"], item["title"], item["content"], item["source_name"],
                item.get("source_type", ""), item["publish_date"],
                json.dumps(item.get("mentioned_vendors", []), ensure_ascii=False),
                item.get("content_type", ""), int(item.get("is_primary_source", False)),
                int(item.get("is_verified", False)), item.get("search_index_count", 0),
                item.get("keyword_heat", 0), item.get("search_engine_coverage", 0),
                item.get("platform_count", 1), item.get("social_interactions", 0),
                item.get("spread_speed_24h", 0), item.get("keyword_relevance", 0),
                int(item.get("has_quantitative_data", False)),
                int(item.get("has_clear_conclusion", False)),
                len(item["content"]),
                json.dumps(item.get("tags", []), ensure_ascii=False),
                json.dumps(item, ensure_ascii=False)
            ))

    for item in cleaned:
        await db.execute(
            "INSERT OR IGNORE INTO cleaned_news (id, raw_id, title, content, source_name, source_type,"
            " source_url, publish_date, mentioned_vendors, content_type, is_valid,"
            " validation_issues, cross_validation_count, has_quantitative_data,"
            " has_clear_conclusion, content_length)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                item.get("id", ""), item.get("id", ""), item["title"], item["content"],
                item["source_name"], item.get("source_type", ""),
                item.get("source_url", ""), item.get("publish_date", ""),
                json.dumps(item.get("mentioned_vendors", []), ensure_ascii=False),
                item.get("content_type", ""), 1,
                json.dumps(item.get("validation_issues", []), ensure_ascii=False),
                item.get("cross_validation_count", 1),
                int(item.get("has_quantitative_data", False)),
                int(item.get("has_clear_conclusion", False)),
                item.get("content_length", 0)
            ))

    # 2. 打分
    scored = score_and_rank(cleaned, DEFAULT_WEIGHTS)
    for s in scored:
        it = s["item"]
        ds = s["dimension_scores"]
        await db.execute(
            "INSERT OR IGNORE INTO scored_news (news_id, rank_position, composite_score,"
            " confidence_level, geo_frequency_score, source_authority_score,"
            " platform_exposure_score, target_alignment_score, info_value_score,"
            " cross_validated, weights_snapshot)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (
                it.get("id", ""), s["rank"], s["composite_score"],
                s["confidence_level"], ds["geo_frequency"], ds["source_authority"],
                ds["platform_exposure"], ds["target_alignment"], ds["info_value"],
                int(s["cross_validated"]),
                json.dumps(DEFAULT_WEIGHTS, ensure_ascii=False)
            ))

    # 3. 时间轴
    for evt in TIMELINE_SEED:
        await db.execute(
            "INSERT OR IGNORE INTO timeline_events (id, date, vendor, event_type, importance, title, description, source)"
            " VALUES (?,?,?,?,?,?,?,?)",
            (evt["id"], evt["date"], evt["vendor"], evt["event_type"],
             evt["importance"], evt["title"], evt["description"], evt.get("source", "")))

    # 4. 策略
    for s in STRATEGY_SEED:
        await db.execute(
            "INSERT INTO strategies (priority, title, items, category) VALUES (?,?,?,?)",
            (s["priority"], s["title"],
             json.dumps(s["items"], ensure_ascii=False), s.get("category", "")))

    # 5. 定位
    await db.execute(
        "INSERT OR REPLACE INTO system_config (key, value) VALUES ('current_positioning', ?)",
        (json.dumps(POSITIONING_SEED, ensure_ascii=False),))

    await db.commit()
    return {"status": "seeded", "news": len(cleaned), "events": len(TIMELINE_SEED), "strategies": len(STRATEGY_SEED)}
