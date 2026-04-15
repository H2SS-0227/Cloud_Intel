"use client";

import { useState, useEffect, useCallback } from "react";
import {
  api,
  ScoredNews,
  DashboardStats,
  TimelineEvent,
  StrategyOverview,
  Vendor,
  MarketData,
  FeedbackReasons,
  FeedbackStats,
  Weights,
} from "@/lib/api";
import {
  BarChart3,
  Newspaper,
  TrendingUp,
  Calendar,
  Target,
  Settings,
  RefreshCw,
  Star,
  Trash2,
  ThumbsUp,
  ThumbsDown,
  ChevronRight,
  Zap,
  Shield,
  Info,
  X,
} from "lucide-react";
import DataComparison from "@/components/DataComparison";

// ==================== Vendor color map ====================
const VENDOR_COLORS: Record<string, string> = {
  alicloud: "#ff6a00", volcengine: "#3b82f6", baidu: "#2563eb",
  tencent: "#06b6d4", huawei: "#cf090b", aws: "#ff9900",
  azure: "#0078d4", google: "#4285f4",
};
const VENDOR_BG: Record<string, string> = {
  alicloud: "rgba(255,106,0,0.15)", volcengine: "rgba(59,130,246,0.15)",
  baidu: "rgba(37,99,235,0.15)", tencent: "rgba(6,182,212,0.15)",
  huawei: "rgba(207,9,11,0.15)", aws: "rgba(255,153,0,0.15)",
  azure: "rgba(0,120,212,0.15)", google: "rgba(66,133,244,0.15)",
};

function getVendorIdFromName(name: string): string {
  const map: Record<string, string> = {
    "阿里云": "alicloud", "火山引擎": "volcengine", "百度智能云": "baidu",
    "腾讯云": "tencent", "华为云": "huawei", "AWS": "aws",
    "Azure": "azure", "Google Cloud": "google",
  };
  return map[name] || "alicloud";
}

// ==================== Feedback Modal ====================
function FeedbackModal({
  news,
  onClose,
  reasons,
  onSubmit,
}: {
  news: ScoredNews;
  onClose: () => void;
  reasons: FeedbackReasons;
  onSubmit: (action: "highlight" | "delete", reason: string) => void;
}) {
  const [action, setAction] = useState<"highlight" | "delete">("highlight");
  const [reason, setReason] = useState("");
  const currentReasons = action === "highlight" ? reasons.highlight : reasons.delete;

  return (
    <div className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
      <div className="bg-bg-secondary border border-[#2a3555] rounded-xl max-w-lg w-full p-6 shadow-2xl animate-fade-in">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-bold">反馈评价</h3>
          <button onClick={onClose} className="text-gray-400 hover:text-white"><X size={20} /></button>
        </div>
        <p className="text-sm text-gray-400 mb-4 line-clamp-2">{news.title}</p>

        {/* Action selector */}
        <div className="flex gap-3 mb-4">
          <button
            onClick={() => { setAction("highlight"); setReason(""); }}
            className={`flex-1 flex items-center justify-center gap-2 py-3 rounded-lg border transition-all ${
              action === "highlight"
                ? "border-green-500 bg-green-500/10 text-green-400"
                : "border-[#2a3555] text-gray-400 hover:border-green-500/50"
            }`}
          >
            <ThumbsUp size={18} /> 标记重要
          </button>
          <button
            onClick={() => { setAction("delete"); setReason(""); }}
            className={`flex-1 flex items-center justify-center gap-2 py-3 rounded-lg border transition-all ${
              action === "delete"
                ? "border-red-500 bg-red-500/10 text-red-400"
                : "border-[#2a3555] text-gray-400 hover:border-red-500/50"
            }`}
          >
            <ThumbsDown size={18} /> 标记删除
          </button>
        </div>

        {/* Reason selector */}
        <div className="mb-4">
          <p className="text-sm text-gray-400 mb-2">选择归因原因：</p>
          <div className="flex flex-wrap gap-2">
            {currentReasons.map((r) => (
              <button
                key={r}
                onClick={() => setReason(r)}
                className={`px-3 py-1.5 rounded-full text-xs border transition-all ${
                  reason === r
                    ? action === "highlight"
                      ? "border-green-500 bg-green-500/15 text-green-400"
                      : "border-red-500 bg-red-500/15 text-red-400"
                    : "border-[#2a3555] text-gray-400 hover:border-gray-500"
                }`}
              >
                {r}
              </button>
            ))}
          </div>
        </div>

        {/* Dimension scores preview */}
        {news.dimension_scores && (
          <div className="mb-4 p-3 rounded-lg bg-bg-card border border-[#2a3555]">
            <p className="text-xs text-gray-500 mb-2">当前维度评分</p>
            <div className="grid grid-cols-5 gap-2 text-xs">
              {Object.entries(news.dimension_scores).map(([k, v]) => (
                <div key={k} className="text-center">
                  <div className="text-gray-400">{k.split("_").map(w => w[0].toUpperCase()).join("")}</div>
                  <div className="font-bold text-white">{(v as number).toFixed(0)}</div>
                </div>
              ))}
            </div>
          </div>
        )}

        <button
          onClick={() => { if (reason) onSubmit(action, reason); }}
          disabled={!reason}
          className={`w-full py-3 rounded-lg font-semibold text-sm transition-all ${
            reason
              ? action === "highlight"
                ? "bg-green-600 hover:bg-green-500 text-white"
                : "bg-red-600 hover:bg-red-500 text-white"
              : "bg-gray-700 text-gray-500 cursor-not-allowed"
          }`}
        >
          提交反馈
        </button>
      </div>
    </div>
  );
}

// ==================== News Card ====================
function NewsCard({
  news,
  rank,
  onFeedback,
}: {
  news: ScoredNews;
  rank: number;
  onFeedback: (news: ScoredNews) => void;
}) {
  const vid = news.mentioned_vendors[0] ? getVendorIdFromName(news.mentioned_vendors[0]) : "alicloud";
  const isHighlighted = news.user_action === "highlight";
  const isDeleted = news.user_action === "delete";

  return (
    <div
      className={`flex gap-4 p-4 rounded-lg border transition-all hover:border-blue-500/30 hover:bg-bg-card-hover group ${
        isHighlighted
          ? "border-green-500/30 bg-green-500/5"
          : isDeleted
          ? "border-red-500/30 bg-red-500/5 opacity-60"
          : "border-[#2a3555] bg-[#1a2035]/50"
      }`}
    >
      <div className={`text-2xl font-extrabold min-w-[40px] text-center pt-1 ${rank <= 3 ? "gradient-text" : "text-blue-500/60"}`}>
        {rank}
      </div>
      <div className="flex-1 min-w-0">
        <div className="font-semibold text-sm mb-1 leading-relaxed">{news.title}</div>
        <p className="text-xs text-gray-400 line-clamp-2 mb-2">{news.content}</p>
        <div className="flex items-center gap-3 text-xs text-gray-500 flex-wrap">
          {news.mentioned_vendors.map((v) => {
            const vId = getVendorIdFromName(v);
            return (
              <span key={v} className="px-2 py-0.5 rounded font-semibold text-[11px]"
                style={{ background: VENDOR_BG[vId], color: VENDOR_COLORS[vId] }}>
                {v}
              </span>
            );
          })}
          <span>📌 {news.content_type}</span>
          <span>📅 {news.publish_date?.slice(0, 10)}</span>
          <span>📰 {news.source_name}</span>

          {/* Score bar */}
          <div className="flex items-center gap-1.5 ml-auto">
            <span className={`px-1.5 py-0.5 rounded text-[10px] font-bold ${
              news.composite_score >= 85 ? "bg-green-500/15 text-green-400" :
              news.composite_score >= 70 ? "bg-blue-500/15 text-blue-400" :
              news.composite_score >= 50 ? "bg-yellow-500/15 text-yellow-400" :
              "bg-red-500/15 text-red-400"
            }`}>
              {news.confidence_level}
            </span>
            <div className="w-14 h-1.5 bg-[#2a3555] rounded-full overflow-hidden">
              <div className="h-full rounded-full bg-gradient-to-r from-blue-500 to-purple-500"
                style={{ width: `${news.composite_score}%` }} />
            </div>
            <span className="font-bold text-white">{news.composite_score.toFixed(0)}</span>
          </div>
        </div>
      </div>

      {/* Feedback buttons */}
      <div className="flex flex-col gap-2 opacity-0 group-hover:opacity-100 transition-opacity">
        <button onClick={() => onFeedback(news)}
          className="p-1.5 rounded-md border border-[#2a3555] hover:border-green-500 hover:bg-green-500/10 text-gray-500 hover:text-green-400 transition-all"
          title="反馈评价">
          <Star size={14} />
        </button>
      </div>
    </div>
  );
}

// ==================== Main Page ====================
export default function Home() {
  const [section, setSection] = useState("overview");
  const [news, setNews] = useState<ScoredNews[]>([]);
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [timeline, setTimeline] = useState<TimelineEvent[]>([]);
  const [strategies, setStrategies] = useState<StrategyOverview | null>(null);
  const [vendors, setVendors] = useState<Vendor[]>([]);
  const [marketData, setMarketData] = useState<MarketData | null>(null);
  const [feedbackReasons, setFeedbackReasons] = useState<FeedbackReasons>({ highlight: [], delete: [] });
  const [feedbackStats, setFeedbackStats] = useState<FeedbackStats | null>(null);
  const [weights, setWeights] = useState<Weights | null>(null);
  const [selectedNews, setSelectedNews] = useState<ScoredNews | null>(null);
  const [newsFilter, setNewsFilter] = useState("all");
  const [tlFilter, setTlFilter] = useState("all");
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const loadAll = useCallback(async () => {
    try {
      const [n, s, t, st, v, md, fr, fs, w] = await Promise.all([
        api.getNews(), api.getDashboardStats(), api.getTimeline(),
        api.getStrategies(), api.getVendors(), api.getMarketData(),
        api.getFeedbackReasons(), api.getFeedbackStats(), api.getWeights(),
      ]);
      setNews(n); setStats(s); setTimeline(t); setStrategies(st);
      setVendors(v); setMarketData(md); setFeedbackReasons(fr);
      setFeedbackStats(fs); setWeights(w);
    } catch (e) {
      console.error("Failed to load data:", e);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { loadAll(); }, [loadAll]);

  const handleRefresh = async () => {
    setRefreshing(true);
    await loadAll();
    setRefreshing(false);
  };

  const handleFeedback = async (action: "highlight" | "delete", reason: string) => {
    if (!selectedNews) return;
    try {
      await api.submitFeedback(selectedNews.id, action, reason);
      setSelectedNews(null);
      await loadAll();
    } catch (e) { console.error("Feedback failed:", e); }
  };

  const filteredNews = newsFilter === "all" ? news : news.filter(n => n.mentioned_vendors.includes(newsFilter));
  const filteredTl = tlFilter === "all" ? timeline : timeline.filter(t => t.vendor === tlFilter);

  const NAV = [
    { id: "overview", label: "总览仪表盘", icon: BarChart3 },
    { id: "news", label: "近期资讯", icon: Newspaper, badge: news.length },
    { id: "data", label: "数据对比", icon: TrendingUp },
    { id: "timeline", label: "重要发声", icon: Calendar },
    { id: "strategy", label: "策略建议", icon: Target },
    { id: "feedback", label: "反馈中心", icon: Shield },
  ];

  if (loading) {
    return (
      <div className="fixed inset-0 bg-bg-primary flex flex-col items-center justify-center z-50">
        <div className="w-14 h-14 border-3 border-[#2a3555] border-t-blue-500 rounded-full animate-spin" />
        <p className="mt-4 text-sm text-gray-500">正在初始化智能情报系统...</p>
      </div>
    );
  }

  return (
    <div className="flex min-h-screen">
      {/* Sidebar */}
      <nav className="w-[260px] bg-bg-secondary border-r border-[#2a3555] fixed inset-y-0 left-0 z-40 flex flex-col">
        <div className="p-6 border-b border-[#2a3555]">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-blue-500 to-purple-500 flex items-center justify-center text-lg shadow-lg shadow-blue-500/30">
              ☁️
            </div>
            <div>
              <div className="font-bold gradient-text">Cloud Intel</div>
              <div className="text-[11px] text-gray-500">智能云市场情报平台 v2.0</div>
            </div>
          </div>
        </div>
        <div className="flex-1 p-3 flex flex-col gap-1">
          {NAV.map(({ id, label, icon: Icon, badge }) => (
            <button key={id} onClick={() => setSection(id)}
              className={`flex items-center gap-3 px-4 py-3 rounded-lg text-sm transition-all relative ${
                section === id
                  ? "bg-blue-500/12 text-blue-400 border border-blue-500/20"
                  : "text-gray-400 hover:bg-blue-500/8 hover:text-gray-200 border border-transparent"
              }`}>
              {section === id && <div className="absolute left-0 top-1/2 -translate-y-1/2 w-[3px] h-5 bg-blue-500 rounded-r" />}
              <Icon size={18} />
              <span>{label}</span>
              {badge !== undefined && (
                <span className="ml-auto bg-blue-500 text-white text-[11px] px-2 py-0.5 rounded-full font-semibold">{badge}</span>
              )}
            </button>
          ))}
        </div>
        <div className="p-4 border-t border-[#2a3555]">
          <div className="flex items-center gap-2 text-xs text-gray-500">
            <div className="w-2 h-2 rounded-full bg-green-500 shadow-sm shadow-green-500/50 animate-pulse-glow" />
            {stats ? `最后更新: ${new Date(stats.last_updated).toLocaleTimeString("zh-CN", { hour: "2-digit", minute: "2-digit" })}` : "系统就绪"}
          </div>
        </div>
      </nav>

      {/* Main */}
      <main className="ml-[260px] flex-1 min-h-screen">
        <header className="sticky top-0 z-30 px-8 py-5 flex items-center justify-between border-b border-[#2a3555] bg-bg-secondary/80 backdrop-blur-xl">
          <div>
            <h1 className="text-xl font-bold">{NAV.find(n => n.id === section)?.label}</h1>
            <p className="text-sm text-gray-500 mt-1">实时监控国内外主流云厂商动态与市场趋势</p>
          </div>
          <button onClick={handleRefresh}
            className="flex items-center gap-2 px-4 py-2 rounded-lg border border-[#2a3555] bg-bg-card text-sm hover:border-blue-500 transition-all">
            <RefreshCw size={14} className={refreshing ? "animate-spin" : ""} />
            刷新数据
          </button>
        </header>

        <div className="p-8">
          {/* ====== OVERVIEW ====== */}
          {section === "overview" && (
            <div className="animate-fade-in space-y-6">
              {/* Stats cards */}
              <div className="grid grid-cols-4 gap-4">
                {[
                  { label: "📰 今日资讯总数", value: stats?.total_news ?? "--", sub: stats?.news_change, gradient: "from-blue-500 to-purple-500" },
                  { label: "☁️ 监控云厂商", value: 8, sub: "覆盖国内外主流厂商", gradient: "from-cyan-500 to-blue-500" },
                  { label: "📢 重要发声事件", value: stats?.event_count ?? "--", sub: "本月关键事件", gradient: "from-green-500 to-cyan-500" },
                  { label: "🎯 策略建议", value: stats?.strategy_count ?? "--", sub: "AI 智能生成", gradient: "from-orange-500 to-red-500" },
                ].map((s, i) => (
                  <div key={i} className="bg-bg-card border border-[#2a3555] rounded-xl p-5 relative overflow-hidden card-glow transition-all hover:-translate-y-0.5">
                    <div className={`absolute top-0 left-0 right-0 h-0.5 bg-gradient-to-r ${s.gradient}`} />
                    <div className="text-xs text-gray-500 mb-2">{s.label}</div>
                    <div className={`text-3xl font-bold bg-gradient-to-r ${s.gradient} bg-clip-text text-transparent`}>{s.value}</div>
                    <div className="text-xs text-gray-500 mt-1">{s.sub}</div>
                  </div>
                ))}
              </div>

              {/* Score overview */}
              {stats && (
                <div className="bg-bg-card border border-[#2a3555] rounded-xl p-5 card-glow">
                  <h3 className="font-semibold mb-3 flex items-center gap-2"><Shield size={18} className="text-blue-400" /> 信息质量评分概览</h3>
                  <div className="grid grid-cols-3 gap-4">
                    <div className="text-center p-3 bg-bg-primary rounded-lg">
                      <div className="text-2xl font-bold text-blue-400">{stats.avg_score.toFixed(1)}</div>
                      <div className="text-xs text-gray-500">平均质量分</div>
                    </div>
                    <div className="text-center p-3 bg-bg-primary rounded-lg">
                      <div className="text-2xl font-bold text-green-400">{stats.high_confidence_count}</div>
                      <div className="text-xs text-gray-500">高可信资讯</div>
                    </div>
                    <div className="text-center p-3 bg-bg-primary rounded-lg">
                      <div className="text-2xl font-bold text-cyan-400">{feedbackStats?.total_feedbacks ?? 0}</div>
                      <div className="text-xs text-gray-500">用户反馈数</div>
                    </div>
                  </div>
                </div>
              )}

              {/* Top news */}
              <div className="bg-bg-card border border-[#2a3555] rounded-xl p-5 card-glow">
                <div className="flex items-center justify-between mb-4">
                  <h3 className="font-semibold flex items-center gap-2">🔥 今日热点快报</h3>
                  <button onClick={() => setSection("news")} className="text-xs text-blue-400 flex items-center gap-1 hover:text-blue-300">
                    查看全部 <ChevronRight size={14} />
                  </button>
                </div>
                <div className="space-y-3">
                  {news.slice(0, 5).map((n, i) => (
                    <NewsCard key={n.id} news={n} rank={i + 1} onFeedback={setSelectedNews} />
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* ====== NEWS ====== */}
          {section === "news" && (
            <div className="animate-fade-in">
              <div className="bg-bg-card border border-[#2a3555] rounded-xl p-5 card-glow">
                <div className="flex items-center justify-between mb-4">
                  <h3 className="font-semibold flex items-center gap-2">📰 实时资讯聚合（按信息质量排序）</h3>
                  <div className="flex gap-2 flex-wrap">
                    <button onClick={() => setNewsFilter("all")}
                      className={`px-3 py-1 rounded-full text-xs border transition-all ${newsFilter === "all" ? "border-blue-500 bg-blue-500/15 text-blue-400" : "border-[#2a3555] text-gray-400"}`}>
                      全部
                    </button>
                    {vendors.map(v => (
                      <button key={v.id} onClick={() => setNewsFilter(v.name)}
                        className={`px-3 py-1 rounded-full text-xs border transition-all ${newsFilter === v.name ? "border-blue-500 bg-blue-500/15 text-blue-400" : "border-[#2a3555] text-gray-400"}`}>
                        {v.icon} {v.short}
                      </button>
                    ))}
                  </div>
                </div>
                <div className="space-y-3">
                  {filteredNews.map((n, i) => (
                    <NewsCard key={n.id} news={n} rank={i + 1} onFeedback={setSelectedNews} />
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* ====== DATA ====== */}
          {section === "data" && marketData && (
            <DataComparison marketData={marketData} />
          )}

          {/* ====== TIMELINE ====== */}
          {section === "timeline" && (
            <div className="animate-fade-in">
              <div className="bg-bg-card border border-[#2a3555] rounded-xl p-5 card-glow">
                <h3 className="font-semibold mb-4 flex items-center gap-2">🗓️ 云厂商重要发声时间轴</h3>
                <div className="flex gap-2 flex-wrap mb-6">
                  <button onClick={() => setTlFilter("all")}
                    className={`px-3 py-1 rounded-full text-xs border ${tlFilter === "all" ? "border-blue-500 bg-blue-500/15 text-blue-400" : "border-[#2a3555] text-gray-400"}`}>
                    全部厂商
                  </button>
                  {vendors.map(v => (
                    <button key={v.id} onClick={() => setTlFilter(v.id)}
                      className={`px-3 py-1 rounded-full text-xs border ${tlFilter === v.id ? "border-blue-500 bg-blue-500/15 text-blue-400" : "border-[#2a3555] text-gray-400"}`}>
                      {v.icon} {v.short}
                    </button>
                  ))}
                </div>
                <div className="relative pl-10">
                  <div className="absolute left-[19px] top-0 bottom-0 w-0.5 bg-gradient-to-b from-blue-500 via-purple-500 to-cyan-500" />
                  {filteredTl.map(evt => {
                    const color = VENDOR_COLORS[evt.vendor] || "#3b82f6";
                    const bg = VENDOR_BG[evt.vendor] || "rgba(59,130,246,0.15)";
                    const vName = vendors.find(v => v.id === evt.vendor)?.name || evt.vendor;
                    return (
                      <div key={evt.id} className="relative mb-6 pl-6">
                        <div className={`absolute -left-[28px] top-1.5 w-4 h-4 rounded-full bg-bg-card border-[3px] z-10 ${
                          evt.importance === "critical" ? "border-red-500 shadow-red-500/40 shadow-sm" :
                          evt.importance === "important" ? "border-orange-500 shadow-orange-500/40 shadow-sm" :
                          "border-blue-500"
                        }`} />
                        <div className="text-xs text-gray-500 mb-1.5">{evt.date}</div>
                        <div className="bg-[#1a2035]/60 border border-[#2a3555] rounded-lg p-4 hover:border-blue-500/30 transition-all">
                          <div className="flex items-center gap-2 mb-2">
                            <span className="px-2 py-0.5 rounded text-[11px] font-semibold" style={{ background: bg, color }}>{vName}</span>
                            <span className="px-2 py-0.5 rounded text-[11px] bg-purple-500/15 text-purple-400">{evt.event_type}</span>
                          </div>
                          <h4 className="font-semibold text-sm mb-1">{evt.title}</h4>
                          <p className="text-xs text-gray-400 leading-relaxed">{evt.description}</p>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            </div>
          )}

          {/* ====== STRATEGY ====== */}
          {section === "strategy" && strategies && (
            <div className="animate-fade-in space-y-6">
              <div className="bg-bg-card border border-[#2a3555] rounded-xl p-5 card-glow">
                <h3 className="font-semibold mb-3 flex items-center gap-2">🔍 {strategies.current_positioning.title}</h3>
                <ul className="space-y-2">
                  {strategies.current_positioning.points.map((p, i) => (
                    <li key={i} className="flex gap-2 text-sm text-gray-300 leading-relaxed">
                      <span className="text-cyan-400 shrink-0">▸</span>
                      <span>{p}</span>
                    </li>
                  ))}
                </ul>
              </div>
              <div className="grid grid-cols-2 gap-5">
                {strategies.strategies.map(s => (
                  <div key={s.id} className="bg-[#1a2035]/60 border border-[#2a3555] rounded-xl p-5 card-glow">
                    <span className={`inline-block px-2.5 py-1 rounded text-[11px] font-bold mb-3 ${
                      s.priority === "high" ? "bg-red-500/15 text-red-400" :
                      s.priority === "medium" ? "bg-orange-500/15 text-orange-400" :
                      "bg-green-500/15 text-green-400"
                    }`}>
                      {s.priority === "high" ? "⚡ 高优先级" : s.priority === "medium" ? "📌 中优先级" : "💡 建议关注"}
                    </span>
                    <h4 className="font-semibold text-sm mb-3">{s.title}</h4>
                    <ul className="space-y-2">
                      {s.items.map((item, i) => (
                        <li key={i} className="flex gap-2 text-xs text-gray-400 leading-relaxed border-b border-[#2a3555]/50 pb-2 last:border-0">
                          <span className="text-blue-400 shrink-0">▸</span>
                          <span>{item}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* ====== FEEDBACK CENTER ====== */}
          {section === "feedback" && (
            <div className="animate-fade-in space-y-6">
              {/* Weights display */}
              {weights && (
                <div className="bg-bg-card border border-[#2a3555] rounded-xl p-5 card-glow">
                  <h3 className="font-semibold mb-4 flex items-center gap-2"><Zap size={18} className="text-yellow-400" /> 当前评分权重配置</h3>
                  <div className="grid grid-cols-5 gap-4">
                    {[
                      { key: "geo_frequency", label: "GEO频次", val: weights.geo_frequency },
                      { key: "source_authority", label: "来源权威", val: weights.source_authority },
                      { key: "platform_exposure", label: "平台曝光", val: weights.platform_exposure },
                      { key: "target_alignment", label: "目标对齐", val: weights.target_alignment },
                      { key: "info_value", label: "信息价值", val: weights.info_value },
                    ].map(w => (
                      <div key={w.key} className="text-center p-3 bg-bg-primary rounded-lg">
                        <div className="text-xs text-gray-500 mb-1">{w.label}</div>
                        <div className="text-xl font-bold text-blue-400">{(w.val * 100).toFixed(0)}%</div>
                        <div className="w-full h-1.5 bg-[#2a3555] rounded-full mt-2 overflow-hidden">
                          <div className="h-full bg-gradient-to-r from-blue-500 to-purple-500 rounded-full" style={{ width: `${w.val * 200}%` }} />
                        </div>
                      </div>
                    ))}
                  </div>
                  {weights.adjustment_reason && (
                    <div className="mt-3 text-xs text-gray-500 flex items-center gap-1">
                      <Info size={12} /> {weights.adjustment_reason} · 置信度: {(weights.confidence * 100).toFixed(0)}%
                    </div>
                  )}
                </div>
              )}

              {/* Feedback stats */}
              {feedbackStats && (
                <div className="bg-bg-card border border-[#2a3555] rounded-xl p-5 card-glow">
                  <h3 className="font-semibold mb-4 flex items-center gap-2"><Shield size={18} className="text-green-400" /> 反馈统计</h3>
                  <div className="grid grid-cols-4 gap-4 mb-4">
                    <div className="text-center p-3 bg-bg-primary rounded-lg">
                      <div className="text-2xl font-bold text-white">{feedbackStats.total_feedbacks}</div>
                      <div className="text-xs text-gray-500">总反馈数</div>
                    </div>
                    <div className="text-center p-3 bg-bg-primary rounded-lg">
                      <div className="text-2xl font-bold text-green-400">{feedbackStats.highlight_count}</div>
                      <div className="text-xs text-gray-500">标记重要</div>
                    </div>
                    <div className="text-center p-3 bg-bg-primary rounded-lg">
                      <div className="text-2xl font-bold text-red-400">{feedbackStats.delete_count}</div>
                      <div className="text-xs text-gray-500">标记删除</div>
                    </div>
                    <div className="text-center p-3 bg-bg-primary rounded-lg">
                      <div className="text-2xl font-bold text-purple-400">{feedbackStats.weight_adjustments_count}</div>
                      <div className="text-xs text-gray-500">权重调整次数</div>
                    </div>
                  </div>

                  {/* Source lists */}
                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <h4 className="text-xs font-semibold text-green-400 mb-2">✅ 来源白名单</h4>
                      <div className="flex flex-wrap gap-1.5">
                        {feedbackStats.source_whitelist.length > 0
                          ? feedbackStats.source_whitelist.map(s => <span key={s} className="px-2 py-0.5 rounded bg-green-500/10 text-green-400 text-xs">{s}</span>)
                          : <span className="text-xs text-gray-500">暂无（累积反馈后自动生成）</span>}
                      </div>
                    </div>
                    <div>
                      <h4 className="text-xs font-semibold text-red-400 mb-2">🚫 来源黑名单</h4>
                      <div className="flex flex-wrap gap-1.5">
                        {feedbackStats.source_blacklist.length > 0
                          ? feedbackStats.source_blacklist.map(s => <span key={s} className="px-2 py-0.5 rounded bg-red-500/10 text-red-400 text-xs">{s}</span>)
                          : <span className="text-xs text-gray-500">暂无（连续否决同一来源3次自动加入）</span>}
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* How it works */}
              <div className="bg-gradient-to-br from-blue-500/5 to-purple-500/5 border border-blue-500/20 rounded-xl p-5">
                <h3 className="font-semibold mb-3">🔄 信息清洗打分闭环机制</h3>
                <div className="grid grid-cols-4 gap-4">
                  {[
                    { step: "1", title: "数据采集", desc: "通过 API 接入原始资讯" },
                    { step: "2", title: "清洗去重", desc: "标准化 → 去重 → 交叉验证" },
                    { step: "3", title: "五维打分", desc: "GEO/权威/曝光/对齐/价值" },
                    { step: "4", title: "反馈学习", desc: "用户反馈 → 动态调参" },
                  ].map(s => (
                    <div key={s.step} className="text-center">
                      <div className="w-8 h-8 rounded-full bg-blue-500/20 text-blue-400 font-bold text-sm flex items-center justify-center mx-auto mb-2">{s.step}</div>
                      <div className="text-sm font-semibold mb-1">{s.title}</div>
                      <div className="text-xs text-gray-500">{s.desc}</div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>
      </main>

      {/* Feedback Modal */}
      {selectedNews && (
        <FeedbackModal
          news={selectedNews}
          onClose={() => setSelectedNews(null)}
          reasons={feedbackReasons}
          onSubmit={handleFeedback}
        />
      )}
    </div>
  );
}
