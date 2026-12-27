import type { NextConfig } from "next";

import { securityHeaders } from "./src/shared/security/headers";

const API_ORIGIN = process.env.API_ORIGIN ?? "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  poweredByHeader: false,
  headers: () =>
    Promise.resolve([
      {
        source: "/:path*",
        headers: securityHeaders({ development: process.env.NODE_ENV === "development" }),
      },
    ]),
  // Przeglądarka woła zawsze ten sam adres co strona, więc nie ma CORS (docs/03 §7).
  // Na serwerze robi to Nginx, zanim żądanie dotrze do Next.
  rewrites: () =>
    Promise.resolve([{ source: "/api/:path*", destination: `${API_ORIGIN}/api/:path*` }]),
};

export default nextConfig;
