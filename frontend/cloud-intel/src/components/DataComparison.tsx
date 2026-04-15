"use client";

import { useMemo } from "react";
import {
  Chart as ChartJS,
  ArcElement,
  BarElement,
  CategoryScale,
  LinearScale,
  RadialLinearScale,
  PointElement,
  LineElement,
  Tooltip,
  Legend,
  Filler,
  Title,
} from "chart.js";
import { Pie, Doughnut, Bar, Radar } from "react-chartjs-2";
import type { MarketData } from "@/lib/api";

ChartJS.register(
  ArcElement,
  BarElement,
  CategoryScale,
  LinearScale,
  RadialLinearScale,
  PointElement,
  LineElement,
  Tooltip,
  Legend,
  Filler,
  Title,
);

/* ── colour palette ── */
const COLORS = [
  "#ff6a00", // 阿里云
  "#cf090b", // 华为云
  "#06b6d4", // 腾讯云
  "#2563eb", // 百度智能云
  "#ff9900", // AWS
  "#3b82f6", // 火山引擎
  "#0078d4", // Azure
  "#4285f4", // Google Cloud
];

const COLORS_ALPHA = COLORS.map((c) => c + "33");
const COLORS_HALF = COLORS.map((c) => c + "99");

/* ── shared tooltip/legend theme ── */
const darkTooltip = {
  backgroundColor: "rgba(15,20,40,0.95)",
  titleColor: "#fff",
  bodyColor: "#cbd5e1",
  borderColor: "#2a3555",
  borderWidth: 1,
  padding: 12,
  cornerRadius: 8,
  titleFont: { weight: "bold" as const, size: 13 },
  bodyFont: { size: 12 },
};

const darkLegend = {
  labels: {
    color: "#94a3b8",
    font: { size: 12 },
    padding: 16,
    usePointStyle: true,
    pointStyleWidth: 12,
  },
};

/* ── section wrapper ── */
function ChartCard({
  title,
  source,
  children,
  className = "",
}: {
  title: string;
  source: string;
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <div
      className={`bg-[#111827]/80 border border-[#2a3555] rounded-xl p-6 card-glow transition-all hover:border-blue-500/20 ${className}`}
    >
      <h3 className="font-semibold text-[15px] mb-5 flex items-center gap-2">
        {title}
      </h3>
      <div className="flex justify-center items-center">{children}</div>
      <div className="text-[11px] text-gray-500 mt-4 pt-3 border-t border-[#2a3555] flex items-center gap-1.5">
        📋 数据口径：{source}
      </div>
    </div>
  );
}

/* ━━━━━━━━━━━━━━ Component ━━━━━━━━━━━━━━ */
export default function DataComparison({
  marketData,
}: {
  marketData: MarketData;
}) {
  /* ── IaaS 饼图 ── */
  const iaasPie = useMemo(
    () => ({
      labels: marketData.iaas.labels,
      datasets: [
        {
          data: marketData.iaas.data,
          backgroundColor: COLORS.slice(0, marketData.iaas.labels.length),
          borderColor: "#111827",
          borderWidth: 2,
          hoverBorderColor: "#fff",
          hoverBorderWidth: 2,
          hoverOffset: 8,
        },
      ],
    }),
    [marketData.iaas],
  );

  /* ── SaaS 环形图 ── */
  const saasDoughnut = useMemo(
    () => ({
      labels: marketData.saas.labels,
      datasets: [
        {
          data: marketData.saas.data,
          backgroundColor: COLORS.slice(0, marketData.saas.labels.length),
          borderColor: "#111827",
          borderWidth: 2,
          hoverBorderColor: "#fff",
          hoverBorderWidth: 2,
          hoverOffset: 8,
        },
      ],
    }),
    [marketData.saas],
  );

  /* ── 全球市场柱状图 ── */
  const globalBar = useMemo(
    () => ({
      labels: marketData.global.labels,
      datasets: [
        {
          label: "全球市场份额 (%)",
          data: marketData.global.data,
          backgroundColor: COLORS.slice(
            0,
            marketData.global.labels.length,
          ).map((c) => c + "cc"),
          borderColor: COLORS.slice(0, marketData.global.labels.length),
          borderWidth: 1.5,
          borderRadius: 6,
          borderSkipped: false,
          hoverBackgroundColor: COLORS.slice(
            0,
            marketData.global.labels.length,
          ),
        },
      ],
    }),
    [marketData.global],
  );

  /* ── Token 调用量 水平柱状图 ── */
  const tokenBar = useMemo(
    () => ({
      labels: marketData.token.labels,
      datasets: [
        {
          label: "日均 Token 调用量（亿）",
          data: marketData.token.data,
          backgroundColor: COLORS.slice(
            0,
            marketData.token.labels.length,
          ).map((c) => c + "99"),
          borderColor: COLORS.slice(0, marketData.token.labels.length),
          borderWidth: 1.5,
          borderRadius: 6,
          borderSkipped: false,
        },
      ],
    }),
    [marketData.token],
  );

  /* ── 综合实力雷达图 ── */
  const radarData = useMemo(() => {
    const dims = ["IaaS", "SaaS", "全球化", "Token量", "增长势能"];
    // pick top-5 vendors that appear across all datasets
    const topN = Math.min(5, marketData.iaas.labels.length);
    const datasets = [];
    for (let i = 0; i < topN; i++) {
      const iaasMax = Math.max(...marketData.iaas.data);
      const saasMax = Math.max(...marketData.saas.data);
      const globalMax = Math.max(...marketData.global.data);
      const tokenMax = Math.max(...marketData.token.data);
      datasets.push({
        label: marketData.iaas.labels[i],
        data: [
          ((marketData.iaas.data[i] ?? 0) / iaasMax) * 100,
          ((marketData.saas.data[i] ?? 0) / saasMax) * 100,
          ((marketData.global.data[i] ?? 0) / globalMax) * 100,
          ((marketData.token.data[i] ?? 0) / tokenMax) * 100,
          // 增长势能 = 综合估算
          Math.min(
            100,
            ((marketData.token.data[i] ?? 0) / tokenMax) * 60 +
              ((marketData.iaas.data[i] ?? 0) / iaasMax) * 40,
          ),
        ],
        backgroundColor: COLORS_ALPHA[i],
        borderColor: COLORS[i],
        borderWidth: 2,
        pointBackgroundColor: COLORS[i],
        pointBorderColor: "#111827",
        pointBorderWidth: 2,
        pointRadius: 4,
        pointHoverRadius: 6,
      });
    }
    return { labels: dims, datasets };
  }, [marketData]);

  /* ── stacked comparison bar (IaaS vs SaaS) ── */
  const stackedBar = useMemo(() => {
    // Align by vendor name - use IaaS labels as base
    const labels = marketData.iaas.labels;
    return {
      labels,
      datasets: [
        {
          label: "IaaS 份额 (%)",
          data: marketData.iaas.data,
          backgroundColor: "#3b82f6cc",
          borderColor: "#3b82f6",
          borderWidth: 1,
          borderRadius: { topLeft: 6, topRight: 6 },
          borderSkipped: false,
        },
        {
          label: "SaaS 份额 (%)",
          data: labels.map((l) => {
            const idx = marketData.saas.labels.indexOf(l);
            return idx >= 0 ? marketData.saas.data[idx] : 0;
          }),
          backgroundColor: "#8b5cf6cc",
          borderColor: "#8b5cf6",
          borderWidth: 1,
          borderRadius: { topLeft: 6, topRight: 6 },
          borderSkipped: false,
        },
      ],
    };
  }, [marketData]);

  /* ── chart options ── */
  const pieOpts: any = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      tooltip: {
        ...darkTooltip,
        callbacks: {
          label: (ctx: any) =>
            ` ${ctx.label}: ${ctx.parsed}%`,
        },
      },
      legend: {
        ...darkLegend,
        position: "right",
      },
    },
  };

  const doughnutOpts: any = {
    ...pieOpts,
    cutout: "55%",
    plugins: {
      ...pieOpts.plugins,
      legend: { ...darkLegend, position: "right" },
    },
  };

  const barOpts: any = {
    responsive: true,
    maintainAspectRatio: false,
    indexAxis: "x" as const,
    plugins: {
      tooltip: darkTooltip,
      legend: { display: false },
    },
    scales: {
      x: {
        ticks: { color: "#94a3b8", font: { size: 11 } },
        grid: { color: "#2a355540" },
      },
      y: {
        ticks: {
          color: "#94a3b8",
          font: { size: 11 },
          callback: (v: any) => v + "%",
        },
        grid: { color: "#2a355540" },
      },
    },
  };

  const horizBarOpts: any = {
    responsive: true,
    maintainAspectRatio: false,
    indexAxis: "y" as const,
    plugins: {
      tooltip: darkTooltip,
      legend: { display: false },
    },
    scales: {
      x: {
        ticks: { color: "#94a3b8", font: { size: 11 } },
        grid: { color: "#2a355540" },
      },
      y: {
        ticks: { color: "#94a3b8", font: { size: 11 } },
        grid: { display: false },
      },
    },
  };

  const radarOpts: any = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      tooltip: darkTooltip,
      legend: darkLegend,
    },
    scales: {
      r: {
        angleLines: { color: "#2a355560" },
        grid: { color: "#2a355540" },
        pointLabels: { color: "#94a3b8", font: { size: 12, weight: "600" } },
        ticks: { display: false },
        suggestedMin: 0,
        suggestedMax: 100,
      },
    },
  };

  const stackedOpts: any = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      tooltip: darkTooltip,
      legend: darkLegend,
    },
    scales: {
      x: {
        stacked: true,
        ticks: { color: "#94a3b8", font: { size: 11 } },
        grid: { color: "#2a355540" },
      },
      y: {
        stacked: true,
        ticks: {
          color: "#94a3b8",
          font: { size: 11 },
          callback: (v: any) => v + "%",
        },
        grid: { color: "#2a355540" },
      },
    },
  };

  return (
    <div className="animate-fade-in space-y-6">
      {/* ── Row 1: 饼图 + 环形图 ── */}
      <div className="grid grid-cols-2 gap-6">
        <ChartCard title="☁️ IaaS 市场份额（饼图）" source={marketData.iaas.source}>
          <div className="w-full h-[320px]">
            <Pie data={iaasPie} options={pieOpts} />
          </div>
        </ChartCard>

        <ChartCard title="💼 SaaS 市场份额（环形图）" source={marketData.saas.source}>
          <div className="w-full h-[320px]">
            <Doughnut data={saasDoughnut} options={doughnutOpts} />
          </div>
        </ChartCard>
      </div>

      {/* ── Row 2: 全球份额柱状图 ── */}
      <ChartCard title="🌍 全球云市场份额（柱状图）" source={marketData.global.source}>
        <div className="w-full h-[340px]">
          <Bar data={globalBar} options={barOpts} />
        </div>
      </ChartCard>

      {/* ── Row 3: Token 水平柱状图 + IaaS vs SaaS 堆叠柱状图 ── */}
      <div className="grid grid-cols-2 gap-6">
        <ChartCard
          title="🤖 Token 调用量（水平柱状图）"
          source={marketData.token.source}
        >
          <div className="w-full h-[320px]">
            <Bar data={tokenBar} options={horizBarOpts} />
          </div>
        </ChartCard>

        <ChartCard title="📊 IaaS vs SaaS 对比（堆叠柱状图）" source="IDC/Gartner 2025Q1 综合">
          <div className="w-full h-[320px]">
            <Bar data={stackedBar} options={stackedOpts} />
          </div>
        </ChartCard>
      </div>

      {/* ── Row 4: 综合实力雷达图 ── */}
      <ChartCard title="🎯 云厂商综合实力对比（雷达图）" source="多维度综合评估（IaaS/SaaS/全球化/Token量/增长势能）">
        <div className="w-full h-[400px]">
          <Radar data={radarData} options={radarOpts} />
        </div>
      </ChartCard>
    </div>
  );
}
