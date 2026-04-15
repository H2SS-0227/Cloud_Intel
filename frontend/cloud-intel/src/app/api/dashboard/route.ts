import { NextResponse } from "next/server";
import { supabase } from "@/lib/supabase";
import { isLocalMode, proxyToFastAPI } from "@/lib/proxy";

export async function GET(request: Request) {
  if (isLocalMode()) return proxyToFastAPI(request, "/api/dashboard");
  const { searchParams } = new URL(request.url);
  const path = searchParams.get("path") || "stats";

  // Dashboard stats
  if (path === "stats") {
    const { count: total } = await supabase.from("cleaned_news").select("id", { count: "exact", head: true }).eq("is_valid", true);
    const { count: events } = await supabase.from("timeline_events").select("id", { count: "exact", head: true });
    const { count: stratCount } = await supabase.from("strategies").select("id", { count: "exact", head: true }).eq("is_active", true);
    const { data: avgRow } = await supabase.rpc("avg_score");
    const { count: hc } = await supabase.from("scored_news").select("id", { count: "exact", head: true }).gte("composite_score", 70);

    // If RPC doesn't exist, compute manually
    let avgScore = 0;
    if (!avgRow) {
      const { data: scores } = await supabase.from("scored_news").select("composite_score");
      if (scores && scores.length > 0) {
        avgScore = scores.reduce((s, r) => s + (r.composite_score || 0), 0) / scores.length;
      }
    } else {
      avgScore = avgRow as any;
    }

    return NextResponse.json({
      total_news: total || 0,
      news_change: `共 ${total || 0} 条已评分资讯`,
      vendor_count: 8,
      event_count: events || 0,
      strategy_count: stratCount || 0,
      last_updated: new Date().toISOString(),
      high_confidence_count: hc || 0,
      avg_score: Math.round(avgScore * 100) / 100,
    });
  }

  return NextResponse.json({ error: "Unknown path" }, { status: 400 });
}
