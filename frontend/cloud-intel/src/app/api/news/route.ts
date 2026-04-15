import { NextResponse } from "next/server";
import { supabase } from "@/lib/supabase";
import { isLocalMode, proxyToFastAPI } from "@/lib/proxy";

export async function GET(request: Request) {
  if (isLocalMode()) return proxyToFastAPI(request, "/api/news");
  const { searchParams } = new URL(request.url);
  const vendor = searchParams.get("vendor");
  const limit = parseInt(searchParams.get("limit") || "50");
  const offset = parseInt(searchParams.get("offset") || "0");

  let query = supabase
    .from("cleaned_news")
    .select(`
      id, title, content, source_name, source_url, publish_date,
      mentioned_vendors, content_type, has_quantitative_data,
      has_clear_conclusion, content_length, cross_validation_count
    `)
    .eq("is_valid", true)
    .range(offset, offset + limit - 1);

  if (vendor) {
    query = query.contains("mentioned_vendors", [vendor]);
  }

  const { data: cleanedNews, error: newsError } = await query;
  if (newsError) return NextResponse.json({ error: newsError.message }, { status: 500 });

  // Get scores for all news
  const newsIds = (cleanedNews || []).map((n) => n.id);
  const { data: scores } = await supabase
    .from("scored_news")
    .select("*")
    .in("news_id", newsIds);

  // Get latest feedback for each news
  const { data: feedbacks } = await supabase
    .from("user_feedback")
    .select("news_id, action")
    .in("news_id", newsIds)
    .order("created_at", { ascending: false });

  const scoreMap = new Map<string, any>();
  (scores || []).forEach((s) => scoreMap.set(s.news_id, s));

  const fbMap = new Map<string, string>();
  (feedbacks || []).forEach((f) => {
    if (!fbMap.has(f.news_id)) fbMap.set(f.news_id, f.action);
  });

  const results = (cleanedNews || []).map((n) => {
    const s = scoreMap.get(n.id);
    return {
      id: n.id,
      title: n.title,
      content: n.content || "",
      source_name: n.source_name || "",
      source_url: n.source_url || "",
      publish_date: n.publish_date || "",
      mentioned_vendors: n.mentioned_vendors || [],
      content_type: n.content_type || "",
      has_quantitative_data: n.has_quantitative_data || false,
      has_clear_conclusion: n.has_clear_conclusion || false,
      content_length: n.content_length || 0,
      composite_score: s?.composite_score || 0,
      confidence_level: s?.confidence_level || "",
      rank_position: s?.rank_position || 0,
      dimension_scores: {
        geo_frequency: s?.geo_frequency_score || 0,
        source_authority: s?.source_authority_score || 0,
        platform_exposure: s?.platform_exposure_score || 0,
        target_alignment: s?.target_alignment_score || 0,
        info_value: s?.info_value_score || 0,
      },
      cross_validated: s?.cross_validated || false,
      user_action: fbMap.get(n.id) || null,
    };
  });

  // Sort by composite_score descending
  results.sort((a, b) => b.composite_score - a.composite_score);

  return NextResponse.json(results);
}
