// Proxy helper for local FastAPI mode
// When USE_FASTAPI_BACKEND=true, forward requests to FastAPI instead of using Supabase

import { NextResponse } from "next/server";

const FASTAPI_BASE = "http://127.0.0.1:8000";

export function isLocalMode(): boolean {
  return process.env.USE_FASTAPI_BACKEND === "true";
}

export async function proxyToFastAPI(request: Request, path: string): Promise<NextResponse> {
  const url = new URL(request.url);
  const targetUrl = `${FASTAPI_BASE}${path}${url.search}`;

  try {
    const res = await fetch(targetUrl, {
      method: request.method,
      headers: {
        "Content-Type": "application/json",
      },
      body: request.method !== "GET" ? await request.text() : undefined,
    });
    const data = await res.json();
    return NextResponse.json(data, { status: res.status });
  } catch (e: any) {
    return NextResponse.json(
      { error: `FastAPI proxy error: ${e.message}. Is backend running on port 8000?` },
      { status: 502 }
    );
  }
}
