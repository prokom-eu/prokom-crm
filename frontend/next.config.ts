import type { NextConfig } from "next";

import { apiRewrites } from "./src/shared/api/rewrites";
import { securityHeaders } from "./src/shared/security/headers";

const development = process.env.NODE_ENV === "development";

const nextConfig: NextConfig = {
  poweredByHeader: false,
  headers: () =>
    Promise.resolve([
      {
        source: "/:path*",
        headers: securityHeaders({ development }),
      },
    ]),
  // Przeglądarka woła zawsze ten sam adres co strona, więc nie ma CORS (docs/03 §7).
  rewrites: () => Promise.resolve(apiRewrites({ development, apiOrigin: process.env.API_ORIGIN })),
};

export default nextConfig;
