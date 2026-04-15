import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Cloud Intel - 智能云市场情报看板",
  description: "实时监控国内外主流云厂商动态与市场趋势",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="zh-CN">
      <body className="min-h-screen antialiased">
        <div className="bg-grid" />
        <div className="fixed -top-[200px] -left-[200px] w-[600px] h-[600px] rounded-full bg-blue-500 opacity-[0.07] blur-[150px] pointer-events-none" />
        <div className="fixed -bottom-[200px] -right-[200px] w-[600px] h-[600px] rounded-full bg-purple-500 opacity-[0.07] blur-[150px] pointer-events-none" />
        <div className="relative z-10">{children}</div>
      </body>
    </html>
  );
}
