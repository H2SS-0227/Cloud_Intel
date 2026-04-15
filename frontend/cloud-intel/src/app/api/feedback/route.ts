import { NextResponse } from "next/server";
import { supabase } from "@/lib/supabase";
import { computeWeightAdjustments, DEFAULT_WEIGHTS, FEEDBACK_REASONS } from "@/lib/pipeline";
import { isLocalMode, proxyToFastAPI } from "@/lib/proxy";

export async function POST(request: Request) {
  if (isLocalMode()) return proxyToFastAPI(request, "/api/feedback");
  const body = await request.json();
  const { news_id, action, reason } = body;

  // Validate news exists
  const { data: newsRow } = await supabase.from("cleaned_news").select("id, source_name, content_type, mentioned_vendors").eq("id", news_id).single();
  if (!newsRow) return NextResponse.json({ error: `资讯 ${news_id} 不存在` }, { status: 404 });

  // Get dimension scores
  const { data: scoreRow } = await supabase
    .from("scored_news")
    .select("geo_frequency_score, source_authority_score, platform_exposure_score, target_alignment_score, info_value_score")
    .eq("news_id", news_id)
    .order("scored_at", { ascending: false })
    .limit(1)
    .single();

  const dimScores = scoreRow ? {
    geo_frequency: scoreRow.geo_frequency_score || 0,
    source_authority: scoreRow.source_authority_score || 0,
    platform_exposure: scoreRow.platform_exposure_score || 0,
    target_alignment: scoreRow.target_alignment_score || 0,
    info_value: scoreRow.info_value_score || 0,
  } : {};

  const metadata = {
    source_name: newsRow.source_name || "",
    content_type: newsRow.content_type || "",
    mentioned_vendors: newsRow.mentioned_vendors || [],
  };

  // Write feedback
  const fbId = `fb_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`;
  await supabase.from("user_feedback").insert({
    id: fbId, news_id, action, reason,
    dimension_scores: dimScores,
    metadata,
  });

  // Update source lists
  const sourceName = metadata.source_name;
  if (sourceName) {
    const { data: fbStats } = await supabase
      .from("user_feedback")
      .select("action")
      .like("metadata->>source_name", sourceName);

    const hl = (fbStats || []).filter((f) => f.action === "highlight").length;
    const dl = (fbStats || []).filter((f) => f.action === "delete").length;

    if (dl >= 3 && dl > hl * 2) {
      await supabase.from("source_lists").upsert({ source_name: sourceName, list_type: "blacklist", reason: `连续被否决 ${dl} 次` }, { onConflict: "source_name,list_type" });
      await supabase.from("source_lists").delete().eq("source_name", sourceName).eq("list_type", "whitelist");
    } else if (hl >= 3 && hl > dl * 2) {
      await supabase.from("source_lists").upsert({ source_name: sourceName, list_type: "whitelist", reason: `连续被认可 ${hl} 次` }, { onConflict: "source_name,list_type" });
      await supabase.from("source_lists").delete().eq("source_name", sourceName).eq("list_type", "blacklist");
    }
  }

  // Check for weight adjustment
  const { count } = await supabase.from("user_feedback").select("id", { count: "exact", head: true });
  if ((count || 0) >= 5) {
    const { data: allFb } = await supabase.from("user_feedback").select("action, dimension_scores").order("created_at");
    const { data: wRow } = await supabase.from("scoring_weights").select("*").eq("is_active", true).order("id", { ascending: false }).limit(1).single();

    const currentW = wRow ? {
      geo_frequency: wRow.geo_frequency, source_authority: wRow.source_authority,
      platform_exposure: wRow.platform_exposure, target_alignment: wRow.target_alignment, info_value: wRow.info_value,
    } : DEFAULT_WEIGHTS;

    const result = computeWeightAdjustments(
      (allFb || []).map((f) => ({ action: f.action, dimension_scores: f.dimension_scores || {} })),
      currentW
    );

    if (result.confidence >= 0.6) {
      await supabase.from("scoring_weights").update({ is_active: false }).eq("is_active", true);
      await supabase.from("scoring_weights").insert({
        ...result.new_weights,
        is_active: true, confidence: result.confidence, adjustment_reason: result.analysis,
      });
    }
  }

  return NextResponse.json({
    id: fbId, news_id, action, reason,
    dimension_scores: dimScores,
    created_at: new Date().toISOString(),
  });
}

export async function GET(request: Request) {
  if (isLocalMode()) return proxyToFastAPI(request, "/api/feedback");
  const { searchParams } = new URL(request.url);
  const path = searchParams.get("path");

  if (path === "reasons") return NextResponse.json(FEEDBACK_REASONS);

  if (path === "stats") {
    const { count: total } = await supabase.from("user_feedback").select("id", { count: "exact", head: true });
    const { count: hl } = await supabase.from("user_feedback").select("id", { count: "exact", head: true }).eq("action", "highlight");
    const { count: dl } = await supabase.from("user_feedback").select("id", { count: "exact", head: true }).eq("action", "delete");
    const { data: bl } = await supabase.from("source_lists").select("source_name").eq("list_type", "blacklist");
    const { data: wl } = await supabase.from("source_lists").select("source_name").eq("list_type", "whitelist");
    const { count: wc } = await supabase.from("scoring_weights").select("id", { count: "exact", head: true });

    return NextResponse.json({
      total_feedbacks: total || 0,
      highlight_count: hl || 0,
      delete_count: dl || 0,
      source_blacklist: (bl || []).map((b) => b.source_name),
      source_whitelist: (wl || []).map((w) => w.source_name),
      reason_distribution: {},
      weight_adjustments_count: wc || 0,
    });
  }

  if (path === "weights") {
    const { data: wRow } = await supabase.from("scoring_weights").select("*").eq("is_active", true).order("id", { ascending: false }).limit(1).single();
    if (!wRow) {
      return NextResponse.json({
        id: 0, geo_frequency: 0.15, source_authority: 0.30, platform_exposure: 0.15,
        target_alignment: 0.25, info_value: 0.15, is_active: true, confidence: 0,
        adjustment_reason: "", created_at: "",
      });
    }
    return NextResponse.json(wRow);
  }

  return NextResponse.json({ error: "Unknown path" }, { status: 400 });
}
