type Header = { key: string; value: string };

/** Nagłówki każdej strony (docs/21 §2). API ma własne, ostrzejsze, ustawiane przez Django. */
export function securityHeaders({ development }: { development: boolean }): Header[] {
  const headers = [
    { key: "Content-Security-Policy", value: contentSecurityPolicy(development) },
    { key: "X-Content-Type-Options", value: "nosniff" },
    { key: "X-Frame-Options", value: "DENY" },
    { key: "Referrer-Policy", value: "same-origin" },
    { key: "Cross-Origin-Opener-Policy", value: "same-origin" },
    { key: "Permissions-Policy", value: "geolocation=(), microphone=(), payment=(), usb=()" },
  ];
  if (development) return headers;
  return [
    ...headers,
    { key: "Strict-Transport-Security", value: "max-age=31536000; includeSubDomains" },
  ];
}

function contentSecurityPolicy(development: boolean): string {
  // why: Next wstawia skrypty startowe w treść strony. Jednorazowy kod (nonce) zamiast
  // 'unsafe-inline' wprowadza krok 0.6 razem z logowaniem; do tego czasu nie ma tu żadnych danych.
  // 'unsafe-eval' jest potrzebne tylko odświeżaniu kodu w trybie deweloperskim.
  const scripts = `script-src 'self' 'unsafe-inline'${development ? " 'unsafe-eval'" : ""}`;
  return [
    "default-src 'self'",
    scripts,
    "style-src 'self' 'unsafe-inline'",
    "img-src 'self' data: blob:",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
  ].join("; ");
}
