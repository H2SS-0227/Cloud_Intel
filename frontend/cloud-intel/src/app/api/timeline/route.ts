import { NextResponse } from "next/server";
import { supabase } from "@/lib/supabase";
import { isLocalMode, proxyToFastAPI } from "@/lib/proxy";

export async function GET(request: Request) {
  if (isLocalMode()) return proxyToFastAPI(request, "/api/timeline");
  const { searchParams } = new URL(request.url);
  const vendor = searchParams.get("vendor");
  const limit = parseInt(searchParams.get("limit") || "50");

  let query = supabase
    .from("timeline_events")
    .select("*")
    .order("date", { ascending: false })
    .limit(limit);

  if (vendor) query = query.eq("vendor", vendor);

  const { data, error } = await query;
  if (error) return NextResponse.json({ error: error.message }, { status: 500 });

  return NextResponse.json(
    (data || []).map((r) => ({
      id: r.id,
      date: r.date,
      vendor: r.vendor,
      event_type: r.event_type || "",
      importance: r.importance || "normal",
      title: r.title,
      description: r.description || "",
      source: r.source || "",
      created_at: r.created_at || "",
    }))
  );
}

export async function POST(request: Request) {
  const body = await request.json();
  const events = Array.isArray(body) ? body : [body];

  const toInsert = events.map((e, i) => ({
    id: e.id || `evt_${Date.now()}_${i}`,
    date: e.date,
    vendor: e.vendor,
    event_type: e.event_type || "",
    importance: e.importance || "normal",
    title: e.title,
    description: e.description || "",
    source: e.source || "",
  }));

  const { error } = await supabase.from("timeline_events").upsert(toInsert);
  if (error) return NextResponse.json({ error: error.message }, { status: 500 });

  return NextResponse.json({ created: toInsert.length, ids: toInsert.map((e) => e.id) });
}
