import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  reactStrictMode: true,
  experimental: { cpus: 2 },
  distDir: process.env.TWIGGY_DIST || ".next",
  async rewrites() {
    const local = process.env.NODE_ENV === "development" || process.env.TWIGGY_LOCAL_BUILD === "1";
    const url = process.env.API_URL || (local ? "http://127.0.0.1:8001" : "");
    if (!url) throw new Error("Set the server-side API_URL to your HTTPS backend origin.");
    const backend = new URL(url);
    const loopback = ["127.0.0.1", "localhost", "[::1]"].includes(backend.hostname);
    if (backend.username || backend.password || backend.search || backend.hash || backend.pathname !== "/" ||
        (loopback ? !local || Boolean(process.env.VERCEL) : backend.protocol !== "https:")) {
      throw new Error("Use a public HTTPS origin for API_URL, without credentials or path.");
    }
    return [{ source: "/commerce/:path*", destination: backend.origin + "/:path*" }];
  }
};
export default nextConfig;
