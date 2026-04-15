// API types and service layer
const API_BASE = "/api";

export interface ScoredNews {
  id: string;
  title: string;
  content: string;
  source_name: string;
  source_url: string;
  publish_date: string;
  mentioned_vendors: string[];
  content_type: string;
  composite_score: number;
  confidence_level: string;
  rank_position: number;
  dimension_scores: Record<string, number>;
  cross_validated: boolean;
  user_action: string | null;
  has_quantitative_data: boolean;
  has_clear_conclusion: boolean;
  content_length: number;
}

export interface DashboardStats {
  total_news: number;
  news_change: string;
  vendor_count: number;
  event_count: number;
  strategy_count: number;
  last_updated: string;
  high_confidence_count: number;
  avg_score: number;
}

export interface TimelineEvent {
  id: string;
  date: string;
  vendor: string;
  event_type: string;
  importance: string;
  title: string;
  description: string;
  source: string;
}

export interface Strategy {
  id: number;
  priority: string;
  title: string;
  items: string[];
  category: string;
}

export interface StrategyOverview {
  current_positioning: { title: string; points: string[] };
  strategies: Strategy[];
}

export interface FeedbackReasons {
  highlight: string[];
  delete: string[];
}

export interface FeedbackStats {
  total_feedbacks: number;
  highlight_count: number;
  delete_count: number;
  source_blacklist: string[];
  source_whitelist: string[];
  reason_distribution: Record<string, number>;
  weight_adjustments_count: number;
}

export interface Weights {
  id: number;
  geo_frequency: number;
  source_authority: number;
  platform_exposure: number;
  target_alignment: number;
  info_value: number;
  is_active: boolean;
  confidence: number;
  adjustment_reason: string;
  created_at: string;
}

export interface Vendor {
  id: string;
  name: string;
  short: string;
  color: string;
  icon: string;
}

export interface MarketData {
  iaas: { labels: string[]; data: number[]; source: string };
  saas: { labels: string[]; data: number[]; source: string };
  global: { labels: string[]; data: number[]; source: string };
  token: { labels: string[]; data: number[]; source: string };
}

async function fetchJSON<T>(url: string): Promise<T> {
  const res = await fetch(`${API_BASE}${url}`, { cache: "no-store" });
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

async function postJSON<T>(url: string, body: unknown): Promise<T> {
  const res = await fetch(`${API_BASE}${url}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

export const api = {
  getNews: (vendor?: string, limit = 50) =>
    fetchJSON<ScoredNews[]>(`/news${vendor ? `?vendor=${vendor}&limit=${limit}` : `?limit=${limit}`}`),
  getDashboardStats: () => fetchJSON<DashboardStats>("/dashboard?path=stats"),
  getTimeline: (vendor?: string) =>
    fetchJSON<TimelineEvent[]>(`/timeline${vendor ? `?vendor=${vendor}` : ""}`),
  getStrategies: () => fetchJSON<StrategyOverview>("/strategies"),
  getVendors: () => fetchJSON<Vendor[]>("/vendors"),
  getMarketData: () => fetchJSON<MarketData>("/market-data"),
  getFeedbackReasons: () => fetchJSON<FeedbackReasons>("/feedback?path=reasons"),
  getFeedbackStats: () => fetchJSON<FeedbackStats>("/feedback?path=stats"),
  getWeights: () => fetchJSON<Weights>("/feedback?path=weights"),
  getWeightsHistory: () => fetchJSON<Weights[]>("/feedback?path=weights"),
  submitFeedback: (newsId: string, action: "highlight" | "delete", reason: string) =>
    postJSON("/feedback", { news_id: newsId, action, reason }),
};
