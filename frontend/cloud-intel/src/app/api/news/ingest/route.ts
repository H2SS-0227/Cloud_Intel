import { NextResponse } from "next/server";
import { supabase } from "@/lib/supabase";
import { cleansePipeline, scoreAndRank, DEFAULT_WEIGHTS } from "@/lib/pipeline";
import { isLocalMode, proxyToFastAPI } from "@/lib/proxy";

export async function POST(request: Request) {
  if (isLocalMode()) return proxyToFastAPI(request, "/api/news/ingest");
  const start = Date.now();
  const items = await request.json();

  // 1. Generate IDs and insert raw_news
  const rawItems = items.map((item: any, i: number) => ({
    ...item,
    id: item.id || `item_${Date.now()}_${i}_${Math.random().toString(36).slice(2, 8)}`,
  }));

  for (const item of rawItems) {
    await supabase.from("raw_news").upsert({
      id: item.id,
      title: item.title,
      content: item.content || "",
      source_name: item.source_name || "",
      source_type: item.source_type || "",
      source_url: item.source_url || "",
      publish_date: item.publish_date || "",
      mentioned_vendors: item.mentioned_vendors || [],
      content_type: item.content_type || "",
      is_primary_source: item.is_primary_source || false,
      is_verified: item.is_verified || false,
      search_index_count: item.search_index_count || 0,
      keyword_heat: item.keyword_heat || 0,
      search_engine_coverage: item.search_engine_coverage || 0,
      platform_count: item.platform_count || 1,
      social_interactions: item.social_interactions || 0,
      spread_speed_24h: item.spread_speed_24h || 0,
      keyword_relevance: item.keyword_relevance || 0,
      has_quantitative_data: item.has_quantitative_data || false,
      has_clear_conclusion: item.has_clear_conclusion || false,
      content_length: (item.content || "").length,
      tags: item.tags || [],
      raw_json: item,
    });
  }

  // 2. Cleanse
  const result = cleansePipeline(rawItems);
  const cleaned = result.cleaned_items;

  // 3. Insert cleaned_news
  for (const item of cleaned) {
    await supabase.from("cleaned_news").upsert({
      id: item.id || "",
      raw_id: item.id || "",
      title: item.title,
      content: item.content || "",
      source_name: item.source_name || "",
      source_type: item.source_type || "",
      source_url: item.source_url || "",
      publish_date: item.publish_date || "",
      mentioned_vendors: item.mentioned_vendors || [],
      content_type: item.content_type || "",
      is_valid: true,
      cross_validation_count: (item as any).cross_validation_count || 1,
      has_quantitative_data: item.has_quantitative_data || false,
      has_clear_conclusion: item.has_clear_conclusion || false,
      content_length: item.content_length || 0,
    });
  }

  // 4. Get current weights
  const { data: wRow } = await supabase
    .from("scoring_weights")
    .select("*")
    .eq("is_active", true)
    .order("id", { ascending: false })
    .limit(1)
    .single();

  const weights = wRow
    ? {
        geo_frequency: wRow.geo_frequency,
        source_authority: wRow.source_authority,
        platform_exposure: wRow.platform_exposure,
        target_alignment: wRow.target_alignment,
        info_value: wRow.info_value,
      }
    : DEFAULT_WEIGHTS;

  // 5. Score
  const scored = scoreAndRank(cleaned, weights);

  // 6. Insert scored_news
  for (const s of scored) {
    const ds = s.dimension_scores;
    await supabase.from("scored_news").upsert(
      {
        news_id: s.item.id || "",
        rank_position: s.rank,
        composite_score: s.composite_score,
        confidence_level: s.confidence_level,
        geo_frequency_score: ds.geo_frequency,
        source_authority_score: ds.source_authority,
        platform_exposure_score: ds.platform_exposure,
        target_alignment_score: ds.target_alignment,
        info_value_score: ds.info_value,
        cross_validated: s.cross_validated,
        weights_snapshot: weights,
      },
      { onConflict: "news_id" }
    );
  }

  const elapsed = Date.now() - start;
  const avgScore = scored.length > 0
    ? scored.reduce((sum, s) => sum + s.composite_score, 0) / scored.length
    : 0;
  const hc = scored.filter((s) => s.composite_score >= 70).length;

  return NextResponse.json({
    raw_count: rawItems.length,
    cleaned_count: cleaned.length,
    duplicate_count: result.stats.duplicate_count,
    invalid_count: result.stats.invalid_count,
    scored_count: scored.length,
    avg_score: Math.round(avgScore * 100) / 100,
    high_confidence_count: hc,
    processing_time_ms: elapsed,
  });
}
