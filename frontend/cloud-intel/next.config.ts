import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // When deploying to Vercel, API routes are served by Next.js itself.
  // In local dev with FastAPI backend, you can add rewrites back here.
  ...(process.env.USE_FASTAPI_BACKEND === "true"
    ? {
        async rewrites() {
          return [
            {
              source: "/api/:path*",
              destination: "http://127.0.0.1:8000/api/:path*",
            },
          ];
        },
      }
    : {}),
};

export default nextConfig;
