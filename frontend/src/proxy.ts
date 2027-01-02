import { type NextRequest, NextResponse } from "next/server";

import { PAGE_ADDRESS } from "@/shared/navigation";
import { contentSecurityPolicy } from "@/shared/security/headers";

// Pierwsze człony adresów, które otwiera klient.
const PORTAL = ["strefa", "oferta"];
const CSP = "Content-Security-Policy";

/** Kod jednorazowy dla skryptów strony. Next bierze go z polityki w nagłówkach żądania. */
export function proxy(request: NextRequest) {
  const portal = portalAddress(request.nextUrl.pathname);
  if (portal) return NextResponse.redirect(new URL(portal + request.nextUrl.search, request.url));
  const policy = contentSecurityPolicy({
    nonce: btoa(crypto.randomUUID()),
    development: process.env.NODE_ENV === "development",
  });
  const headers = new Headers(request.headers);
  headers.set(CSP, policy);
  // why: układ strony nie zna swojego adresu, a po zalogowaniu trzeba wrócić w to samo miejsce.
  headers.set(PAGE_ADDRESS, request.nextUrl.pathname + request.nextUrl.search);
  const response = NextResponse.next({ request: { headers } });
  response.headers.set(CSP, policy);
  return response;
}

/** Adres przepisany z kartki wielką literą nie może prowadzić klienta do logowania pracowników. */
function portalAddress(pathname: string) {
  const [, first = "", ...rest] = pathname.split("/");
  const meant = first.toLowerCase();
  const isMistyped = first !== meant && PORTAL.includes(meant);
  return isMistyped ? ["", meant, ...rest].join("/") : null;
}

// API ma własną politykę z Django, a gotowe pliki nie są stronami.
export const config = { matcher: "/((?!api/|_next/static/|_next/image).*)" };
