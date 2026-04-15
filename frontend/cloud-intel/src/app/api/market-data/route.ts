import { NextResponse } from "next/server";

export async function GET() {
  return NextResponse.json({
    iaas: {
      labels: ["阿里云", "华为云", "腾讯云", "百度智能云", "AWS(中国)", "火山引擎"],
      data: [32.8, 19.5, 15.8, 8.6, 6.2, 4.5],
      source: "IDC 2025Q4 中国公有云IaaS市场追踪报告",
    },
    saas: {
      labels: ["阿里云", "腾讯云", "华为云", "百度智能云", "火山引擎", "金山云"],
      data: [18.2, 14.6, 12.8, 9.5, 7.2, 5.1],
      source: "IDC 2025Q4 中国SaaS市场追踪报告",
    },
    global: {
      labels: ["AWS", "Azure", "Google Cloud", "阿里云", "华为云", "腾讯云", "IBM Cloud", "Oracle Cloud"],
      data: [31, 25, 12, 6, 3.5, 2.8, 2.5, 2.2],
      source: "Synergy Research Group 2025Q4",
    },
    token: {
      labels: ["火山引擎(豆包)", "阿里云(通义)", "百度智能云(文心)", "腾讯云(混元)", "AWS(Bedrock)", "Azure(OpenAI)", "Google(Gemini)"],
      data: [12000, 8500, 6200, 4800, 15000, 18000, 9500],
      source: "各厂商公开数据及第三方监测, 2026Q1",
    },
  });
}
