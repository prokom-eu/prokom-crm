type Header = { key: string; value: string };

/**
 * Nagłówki każdej strony (docs/21 §2). CSP dokłada `proxy.ts`, bo ma inny kod przy każdym wejściu.
 * API ma własne, ostrzejsze, ustawiane przez Django.
 */
export function securityHeaders({ development }: { development: boolean }): Header[] {
  const headers = [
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

interface Policy {
  /** Kod jednorazowy: skrypt bez niego się nie wykona, także ten wpisany w czyjąś nazwę. */
  nonce: string;
  development: boolean;
}

export function contentSecurityPolicy({ nonce, development }: Policy): string {
  // why: bez 'strict-dynamic', bo pozwala ono działającemu skryptowi dołożyć następny bez kodu.
  // Pliku z `/api` przeglądarka nie weźmie za skrypt, bo dostaje `nosniff` i inny typ.
  // 'unsafe-eval' jest potrzebne tylko odświeżaniu kodu w trybie deweloperskim.
  const scripts = `script-src 'self' 'nonce-${nonce}'${development ? " 'unsafe-eval'" : ""}`;
  return [
    "default-src 'self'",
    scripts,
    // why: okna Radix i paski postępu wpisują style w treść strony. Styl nie wykona kodu.
    "style-src 'self' 'unsafe-inline'",
    "img-src 'self' data: blob:",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
  ].join("; ");
}
