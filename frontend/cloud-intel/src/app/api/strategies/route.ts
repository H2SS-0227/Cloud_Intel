import { NextResponse } from "next/server";
import { supabase } from "@/lib/supabase";
import { isLocalMode, proxyToFastAPI } from "@/lib/proxy";

export async function GET(request: Request) {
  if (isLocalMode()) return proxyToFastAPI(request, "/api/strategies");
  const { data: rows } = await supabase
    .from("strategies")
    .select("*")
    .eq("is_active", true)
    .order("id");

  const strategies = (rows || []).map((r) => ({
    id: r.id,
    priority: r.priority || "medium",
    title: r.title,
    items: r.items || [],
    category: r.category || "",
    generated_at: r.generated_at || "",
  }));

  // Get current positioning
  const { data: posRow } = await supabase
    .from("system_config")
    .select("value")
    .eq("key", "current_positioning")
    .single();

  let positioning = { title: "腾讯云当前核心发声口径", points: [] as string[] };
  if (posRow?.value) {
    try {
      positioning = typeof posRow.value === "string" ? JSON.parse(posRow.value) : posRow.value;
    } catch { /* use default */ }
  }

  return NextResponse.json({ current_positioning: positioning, strategies });
}
