/**
 * 清洗/打分/反馈引擎集成模块 (TypeScript 版本)
 * 从 Python pipeline.py 移植，用于 Vercel Serverless
 */

// ============================================================
// 来源标准化映射
// ============================================================
const SOURCE_NORMALIZATION: Record<string, string> = {
  aliyun: "阿里云", alicloud: "阿里云", "alibaba cloud": "阿里云", 阿里: "阿里云",
  volcengine: "火山引擎", "volcano engine": "火山引擎", 字节云: "火山引擎",
  "baidu cloud": "百度智能云", 百度云: "百度智能云", "baidu ai cloud": "百度智能云",
  "tencent cloud": "腾讯云", tencentcloud: "腾讯云",
  "huawei cloud": "华为云", huaweicloud: "华为云",
  "amazon web services": "AWS", "amazon aws": "AWS",
  "microsoft azure": "Azure", "ms azure": "Azure",
  "google cloud platform": "Google Cloud", gcp: "Google Cloud", 谷歌云: "Google Cloud",
  "36kr": "36氪", huxiu: "虎嗅", tmtpost: "钛媒体", geekpark: "极客公园",
  techcrunch: "TechCrunch", theverge: "The Verge", "the verge": "The Verge",
  reuters: "Reuters", bloomberg: "Bloomberg",
};

const VENDOR_KEYWORDS: Record<string, string[]> = {
  阿里云: ["阿里云", "aliyun", "alicloud", "通义千问", "qwen", "alibaba cloud"],
  火山引擎: ["火山引擎", "volcengine", "豆包", "doubao", "字节跳动"],
  百度智能云: ["百度智能云", "百度云", "文心一言", "ernie", "baidu cloud"],
  腾讯云: ["腾讯云", "tencent cloud", "混元", "hunyuan"],
  华为云: ["华为云", "huawei cloud", "盘古", "pangu"],
  AWS: ["aws", "amazon web services", "bedrock", "sagemaker"],
  Azure: ["azure", "微软云", "microsoft azure", "copilot"],
  "Google Cloud": ["google cloud", "gcp", "gemini", "vertex ai", "谷歌云"],
};

const CONTENT_TYPE_KEYWORDS: Record<string, string[]> = {
  战略发布: ["战略", "策略", "布局", "路线图", "roadmap", "愿景"],
  产品发布: ["发布", "推出", "上线", "launch", "release", "新品", "升级"],
  价格调整: ["价格", "降价", "涨价", "免费", "pricing", "定价", "成本"],
  市场份额: ["市场份额", "market share", "排名", "ranking", "占比"],
  财报数据: ["财报", "营收", "revenue", "利润", "profit", "业绩"],
  技术突破: ["技术", "突破", "benchmark", "性能", "模型", "算法"],
  生态合作: ["合作", "生态", "伙伴", "partner", "联盟"],
  行业报告: ["报告", "研究", "白皮书", "report", "analysis"],
};

const SOURCE_AUTHORITY_TIERS: Record<string, { scoreRange: [number, number]; sources: string[] }> = {
  tier1: {
    scoreRange: [90, 100],
    sources: ["云厂商官网", "官方博客", "新闻稿", "IDC", "Gartner", "Forrester", "Omdia",
      "沙利文", "信通院", "白皮书", "财报", "大会", "发布会", "re:Invent",
      "Cloud Next", "Ignite", "云栖大会", "HC大会", "百度世界", "数字生态"],
  },
  tier2: {
    scoreRange: [70, 89],
    sources: ["36氪", "虎嗅", "钛媒体", "极客公园", "Reuters", "Bloomberg", "TechCrunch",
      "The Verge", "InfoQ", "CSDN", "财新", "第一财经", "Synergy", "Canalys",
      "界面", "新浪", "东方财富", "腾讯新闻"],
  },
  tier3: { scoreRange: [50, 69], sources: ["微信公众号", "知乎", "GitHub", "技术博客", "LinkedIn", "Twitter", "arXiv"] },
  tier4: { scoreRange: [30, 49], sources: ["微博", "抖音", "B站", "个人博客", "小红书", "百家号", "头条号"] },
  tier5: { scoreRange: [0, 29], sources: ["匿名来源", "未知来源", "营销软文", "广告", "用户评论", "贴吧"] },
};

export const DEFAULT_WEIGHTS: Record<string, number> = {
  geo_frequency: 0.15,
  source_authority: 0.30,
  platform_exposure: 0.15,
  target_alignment: 0.25,
  info_value: 0.15,
};

const LEARNING_CONFIG = {
  learning_rate: 0.05,
  min_weight: 0.05,
  max_weight: 0.50,
  decay_factor: 0.95,
  min_feedback_for_adjust: 5,
  confidence_threshold: 0.6,
};

export const FEEDBACK_REASONS = {
  highlight: ["信息有价值", "数据准确", "来源可靠", "与目标高度相关", "独家信息", "战略参考价值高"],
  delete: ["信息不真实", "信息无价值", "信息过时", "来源不可靠", "与目标无关", "重复内容", "营销软文", "标题党", "数据失实"],
};

// ============================================================
// 清洗引擎
// ============================================================
export interface RawItem {
  id?: string;
  title: string;
  content?: string;
  source_name?: string;
  source_type?: string;
  source_url?: string;
  publish_date?: string;
  mentioned_vendors?: string[];
  content_type?: string;
  is_primary_source?: boolean;
  is_verified?: boolean;
  search_index_count?: number;
  keyword_heat?: number;
  search_engine_coverage?: number;
  platform_count?: number;
  social_interactions?: number;
  spread_speed_24h?: number;
  keyword_relevance?: number;
  is_exclusive?: boolean;
  is_first_report?: boolean;
  has_quantitative_data?: boolean;
  has_clear_conclusion?: boolean;
  content_length?: number;
  tags?: string[];
  [key: string]: unknown;
}

function normalizeText(text: string): string {
  if (!text) return "";
  return text
    .replace(/<[^>]+>/g, "")
    .replace(/\s+/g, " ")
    .replace(/[\u200b\u200c\u200d\ufeff]/g, "")
    .trim();
}

function normalizeSource(source: string): string {
  if (!source) return "未知来源";
  const lower = source.toLowerCase().trim();
  for (const [key, normalized] of Object.entries(SOURCE_NORMALIZATION)) {
    if (lower.includes(key)) return normalized;
  }
  return source.trim();
}

function extractVendors(text: string): string[] {
  const vendors: string[] = [];
  const lower = text.toLowerCase();
  for (const [vendor, keywords] of Object.entries(VENDOR_KEYWORDS)) {
    for (const kw of keywords) {
      if (lower.includes(kw.toLowerCase())) {
        vendors.push(vendor);
        break;
      }
    }
  }
  return vendors;
}

function classifyContentType(text: string): string {
  const lower = text.toLowerCase();
  const scores: Record<string, number> = {};
  for (const [ctype, keywords] of Object.entries(CONTENT_TYPE_KEYWORDS)) {
    const score = keywords.filter((kw) => lower.includes(kw.toLowerCase())).length;
    if (score > 0) scores[ctype] = score;
  }
  if (Object.keys(scores).length > 0) {
    return Object.entries(scores).sort((a, b) => b[1] - a[1])[0][0];
  }
  return "其他";
}

function md5Simple(text: string): string {
  // Simple hash for deduplication (not crypto-grade)
  let hash = 0;
  for (let i = 0; i < text.length; i++) {
    const char = text.charCodeAt(i);
    hash = ((hash << 5) - hash + char) | 0;
  }
  return Math.abs(hash).toString(16).padStart(8, "0");
}

function computeFingerprint(title: string, content = ""): string {
  const text = normalizeText(title) + normalizeText(content.slice(0, 200));
  const cleaned = text.toLowerCase().replace(/[^\w\u4e00-\u9fff]/g, "");
  return md5Simple(cleaned);
}

function textSimilarity(t1: string, t2: string): number {
  if (!t1 || !t2) return 0;
  const a = t1.slice(0, 500);
  const b = t2.slice(0, 500);
  const longer = a.length > b.length ? a : b;
  const shorter = a.length > b.length ? b : a;
  if (longer.length === 0) return 1.0;
  let matches = 0;
  for (let i = 0; i < shorter.length; i++) {
    if (longer.includes(shorter[i])) matches++;
  }
  return matches / longer.length;
}

export function cleanseItem(item: RawItem): RawItem & { validation_issues: string[]; is_valid: boolean } {
  const issues: string[] = [];
  if (!item.title) issues.push("missing_title");
  if (!item.source_name && !item.source_url) issues.push("missing_source");
  if (!item.publish_date) issues.push("missing_date");

  item.title = normalizeText(item.title || "");
  item.content = normalizeText(item.content || "");
  item.source_name = normalizeSource(item.source_name || "");

  const fullText = (item.title || "") + " " + (item.content || "");
  if (!item.mentioned_vendors || item.mentioned_vendors.length === 0) {
    item.mentioned_vendors = extractVendors(fullText);
  }
  if (!item.content_type) {
    item.content_type = classifyContentType(fullText);
  }
  item.content_length = (item.content || "").length;

  const content = item.content || "";
  if (!item.has_quantitative_data) {
    item.has_quantitative_data = /\d+\.?\d*\s*[%亿万美元元]/.test(content);
  }
  if (!item.has_clear_conclusion) {
    const conclusionKw = ["结论", "总结", "意味着", "表明", "说明", "预计", "预测", "认为"];
    item.has_clear_conclusion = conclusionKw.some((kw) => content.includes(kw));
  }

  return { ...item, validation_issues: issues, is_valid: issues.length === 0 };
}

export function cleansePipeline(rawItems: RawItem[]) {
  const validated = rawItems.map(cleanseItem);
  const valid = validated.filter((i) => i.is_valid);
  const invalid = validated.filter((i) => !i.is_valid);

  // Deduplicate
  const seenFps = new Map<string, RawItem & { cross_validation_count?: number }>();
  const unique: (RawItem & { cross_validation_count?: number })[] = [];
  const dups: RawItem[] = [];

  for (const item of valid) {
    const fp = computeFingerprint(item.title, item.content);
    if (seenFps.has(fp)) {
      const existing = seenFps.get(fp)!;
      existing.cross_validation_count = (existing.cross_validation_count || 1) + 1;
      dups.push(item);
      continue;
    }

    let isDup = false;
    for (const existing of unique) {
      const sim = textSimilarity(
        (item.title || "") + (item.content || "").slice(0, 200),
        (existing.title || "") + (existing.content || "").slice(0, 200)
      );
      if (sim >= 0.75) {
        existing.cross_validation_count = (existing.cross_validation_count || 1) + 1;
        dups.push(item);
        isDup = true;
        break;
      }
    }

    if (!isDup) {
      seenFps.set(fp, item);
      item.cross_validation_count = item.cross_validation_count || 1;
      unique.push(item);
    }
  }

  return {
    cleaned_items: unique,
    duplicates: dups,
    invalid_items: invalid,
    stats: {
      input_count: rawItems.length,
      valid_count: valid.length,
      invalid_count: invalid.length,
      unique_count: unique.length,
      duplicate_count: dups.length,
    },
  };
}

// ============================================================
// 打分引擎
// ============================================================
function scoreGeoFrequency(item: RawItem): number {
  let score = 0;
  const ic = item.search_index_count || 0;
  if (ic >= 100) score += 40;
  else if (ic >= 50) score += 30;
  else if (ic >= 20) score += 20;
  else if (ic >= 5) score += 10;
  else score += 5;
  score += Math.min((item.keyword_heat || 0) * 0.3, 30);
  score += Math.min((item.search_engine_coverage || 0) * 30, 30);
  return Math.min(score, 100);
}

function scoreSourceAuthority(item: RawItem): number {
  const sourceType = item.source_type || "未知来源";
  const sourceName = item.source_name || "";
  let baseScore = 20;

  for (const [, tierInfo] of Object.entries(SOURCE_AUTHORITY_TIERS)) {
    for (const s of tierInfo.sources) {
      if (sourceType.toLowerCase().includes(s.toLowerCase()) || sourceName.toLowerCase().includes(s.toLowerCase())) {
        const [low, high] = tierInfo.scoreRange;
        baseScore = (low + high) / 2;
        break;
      }
    }
  }

  if (item.is_primary_source) baseScore = Math.min(baseScore * 1.15, 100);
  if (item.is_verified) baseScore = Math.min(baseScore + 5, 100);
  return baseScore;
}

function scorePlatformExposure(item: RawItem): number {
  let score = 0;
  const pc = item.platform_count || 1;
  if (pc >= 10) score += 40;
  else if (pc >= 5) score += 30;
  else if (pc >= 3) score += 20;
  else if (pc >= 2) score += 15;
  else score += 5;

  const si = item.social_interactions || 0;
  if (si >= 100000) score += 35;
  else if (si >= 10000) score += 25;
  else if (si >= 1000) score += 15;
  else if (si >= 100) score += 8;
  else score += 3;

  const ss = item.spread_speed_24h || 0;
  if (ss >= 50) score += 25;
  else if (ss >= 20) score += 18;
  else if (ss >= 5) score += 10;
  else score += 2;
  return Math.min(score, 100);
}

function scoreTargetAlignment(item: RawItem): number {
  let score = 0;
  const MONITORED = ["阿里云", "火山引擎", "百度智能云", "腾讯云", "华为云", "AWS", "Azure", "Google Cloud"];
  const mv = item.mentioned_vendors || [];
  const matchCount = mv.filter((v) => MONITORED.includes(v)).length;
  if (matchCount >= 3) score += 30;
  else if (matchCount >= 2) score += 25;
  else if (matchCount >= 1) score += 20;
  else score += 5;

  const HIGH = ["战略发布", "产品发布", "价格调整", "市场份额", "财报数据", "技术突破", "生态合作"];
  const MED = ["人事变动", "行业报告", "政策解读"];
  const ct = item.content_type || "";
  if (HIGH.includes(ct)) score += 40;
  else if (MED.includes(ct)) score += 25;
  else score += 10;

  score += (item.keyword_relevance || 0) * 30;
  return Math.min(score, 100);
}

function scoreInfoValue(item: RawItem): number {
  let score = 0;
  const pubStr = item.publish_date || "";
  if (pubStr) {
    try {
      const pub = new Date(pubStr);
      const now = new Date();
      const hours = (now.getTime() - pub.getTime()) / 3600000;
      if (hours <= 24) score += 25;
      else if (hours <= 48) score += 20;
      else if (hours <= 72) score += 15;
      else if (hours <= 168) score += 10;
      else score += 5;
    } catch {
      score += 5;
    }
  } else {
    score += 5;
  }

  if (item.is_exclusive) score += 25;
  else if (item.is_first_report) score += 20;
  else score += 8;

  if (item.has_quantitative_data && item.has_clear_conclusion) score += 25;
  else if (item.has_quantitative_data) score += 18;
  else if (item.has_clear_conclusion) score += 12;
  else score += 5;

  const cl = item.content_length || 0;
  if (cl >= 3000) score += 25;
  else if (cl >= 1500) score += 18;
  else if (cl >= 500) score += 12;
  else score += 5;
  return Math.min(score, 100);
}

export function getConfidenceLevel(score: number): string {
  if (score >= 85) return "极高可信";
  if (score >= 70) return "高可信";
  if (score >= 50) return "中等可信";
  if (score >= 30) return "低可信";
  return "存疑";
}

export function scoreSingleItem(item: RawItem, weights: Record<string, number>) {
  const scores: Record<string, number> = {
    geo_frequency: scoreGeoFrequency(item),
    source_authority: scoreSourceAuthority(item),
    platform_exposure: scorePlatformExposure(item),
    target_alignment: scoreTargetAlignment(item),
    info_value: scoreInfoValue(item),
  };
  let composite = Object.entries(scores).reduce(
    (sum, [d, s]) => sum + s * (weights[d] ?? DEFAULT_WEIGHTS[d]),
    0
  );

  const cv = (item as any).cross_validation_count || 0;
  if (cv >= 3) composite = Math.min(composite * 1.1, 100);
  else if (cv >= 2) composite = Math.min(composite * 1.05, 100);

  return {
    dimension_scores: scores,
    composite_score: Math.round(composite * 100) / 100,
    confidence_level: getConfidenceLevel(composite),
    cross_validated: cv >= 2,
  };
}

export function scoreAndRank(items: RawItem[], weights?: Record<string, number>) {
  let w = weights || DEFAULT_WEIGHTS;
  const total = Object.values(w).reduce((a, b) => a + b, 0);
  if (Math.abs(total - 1.0) > 0.01) {
    w = Object.fromEntries(Object.entries(w).map(([k, v]) => [k, v / total]));
  }

  const results = items.map((item) => ({ ...scoreSingleItem(item, w), item }));
  results.sort((a, b) => b.composite_score - a.composite_score);
  return results.map((r, i) => ({ ...r, rank: i + 1 }));
}

// ============================================================
// 反馈学习引擎
// ============================================================
export function computeWeightAdjustments(
  feedbacks: { action: string; dimension_scores: Record<string, number> }[],
  currentWeights: Record<string, number>
) {
  if (feedbacks.length < LEARNING_CONFIG.min_feedback_for_adjust) {
    return {
      new_weights: currentWeights,
      adjustments: {},
      confidence: 0,
      analysis: `反馈不足 (${feedbacks.length}/${LEARNING_CONFIG.min_feedback_for_adjust})`,
    };
  }

  const dims = Object.keys(currentWeights);
  const gradients: Record<string, number> = {};
  dims.forEach((d) => (gradients[d] = 0));
  let validCount = 0;

  feedbacks.forEach((fb, i) => {
    const scores = fb.dimension_scores;
    if (!scores || Object.keys(scores).length === 0) return;
    validCount++;
    const direction = fb.action === "highlight" ? 1 : -1;
    const age = feedbacks.length - i - 1;
    const timeWeight = Math.pow(LEARNING_CONFIG.decay_factor, age);
    const avg = dims.reduce((s, d) => s + (scores[d] || 50), 0) / dims.length;

    dims.forEach((d) => {
      const deviation = ((scores[d] || 50) - avg) / 100;
      gradients[d] += direction * deviation * timeWeight;
    });
  });

  if (validCount === 0) {
    return { new_weights: currentWeights, adjustments: {}, confidence: 0, analysis: "无有效反馈" };
  }

  const maxG = Math.max(...Object.values(gradients).map(Math.abs)) || 1;
  dims.forEach((d) => (gradients[d] /= maxG));

  const lr = LEARNING_CONFIG.learning_rate;
  const adjustments: Record<string, number> = {};
  const newW: Record<string, number> = {};
  dims.forEach((d) => {
    const adj = lr * gradients[d];
    adjustments[d] = Math.round(adj * 1e6) / 1e6;
    newW[d] = Math.max(LEARNING_CONFIG.min_weight, Math.min(LEARNING_CONFIG.max_weight, currentWeights[d] + adj));
  });

  const wTotal = Object.values(newW).reduce((a, b) => a + b, 0);
  dims.forEach((d) => (newW[d] = Math.round((newW[d] / wTotal) * 1e6) / 1e6));
  const confidence = Math.min(validCount / 20, 1.0);

  return {
    new_weights: newW,
    adjustments,
    confidence: Math.round(confidence * 1e4) / 1e4,
    analysis: "权重已根据用户反馈调整",
    valid_feedbacks: validCount,
  };
}
