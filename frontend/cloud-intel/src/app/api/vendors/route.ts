import { NextResponse } from "next/server";

export async function GET() {
  return NextResponse.json([
    { id: "alicloud", name: "阿里云", short: "阿里", color: "#ff6a00", icon: "🟠" },
    { id: "volcengine", name: "火山引擎", short: "火山", color: "#3b82f6", icon: "🔵" },
    { id: "baidu", name: "百度智能云", short: "百度", color: "#2563eb", icon: "🔷" },
    { id: "tencent", name: "腾讯云", short: "腾讯", color: "#06b6d4", icon: "🟦" },
    { id: "huawei", name: "华为云", short: "华为", color: "#cf090b", icon: "🔴" },
    { id: "aws", name: "Amazon AWS", short: "AWS", color: "#ff9900", icon: "🟡" },
    { id: "azure", name: "Microsoft Azure", short: "Azure", color: "#0078d4", icon: "💎" },
    { id: "google", name: "Google Cloud", short: "GCP", color: "#4285f4", icon: "🌐" },
  ]);
}
