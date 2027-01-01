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
      {
        // Adres oferty jest jak klucz: nie może trafić do wyszukiwarki ani do dziennika serwera,
        // który podaje pliki strony (docs/21 §2).
        source: "/oferta/:path*",
        headers: [
          { key: "Referrer-Policy", value: "no-referrer" },
          { key: "X-Robots-Tag", value: "noindex, nofollow" },
        ],
      },
      {
        // why: proxy omija gotowe pliki, a zły adres wśród nich oddaje stronę „nie ma takiego ekranu”.
        source: "/_next/static/:path*",
        headers: [{ key: "Content-Security-Policy", value: "default-src 'none'" }],
      },
    ]),
  // Przeglądarka woła zawsze ten sam adres co strona, więc nie ma CORS (docs/03 §7).
  rewrites: () => Promise.resolve(apiRewrites({ development, apiOrigin: process.env.API_ORIGIN })),
};

export default nextConfig;
