import path from "node:path";
import type { NextConfig } from "next";

// The FastAPI service stays in Python for now; Next proxies its routes (replaces the Vite dev proxy).
const FASTAPI_URL = process.env.FASTAPI_URL ?? "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  /* config options here */
  cacheComponents: true,
  partialPrefetching: true,
  turbopack: {
    // Repo root: lets the app import the Milestone 2 utilities from ../../src (alias @m2/*).
    root: path.resolve(import.meta.dirname, "../.."),
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
  async rewrites() {
    return [
      { source: "/api/:path*", destination: `${FASTAPI_URL}/api/:path*` },
      { source: "/auth/:path*", destination: `${FASTAPI_URL}/auth/:path*` },
      { source: "/users/:path*", destination: `${FASTAPI_URL}/users/:path*` },
      { source: "/users", destination: `${FASTAPI_URL}/users` },
      { source: "/suppliers/:path*", destination: `${FASTAPI_URL}/suppliers/:path*` },
      { source: "/suppliers", destination: `${FASTAPI_URL}/suppliers` },
      { source: "/profiles/:path*", destination: `${FASTAPI_URL}/profiles/:path*` },
      { source: "/inventory/:path*", destination: `${FASTAPI_URL}/inventory/:path*` },
    ];
  },
};

export default nextConfig;
