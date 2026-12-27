import { describe, expect, it } from "vitest";

import { securityHeaders } from "../headers";

function headerValue(name: string, development = false) {
  return securityHeaders({ development }).find((header) => header.key === name)?.value;
}

describe("nagłówki bezpieczeństwa stron", () => {
  it.each([
    ["X-Content-Type-Options", "nosniff"],
    ["X-Frame-Options", "DENY"],
    ["Referrer-Policy", "same-origin"],
    ["Cross-Origin-Opener-Policy", "same-origin"],
    ["Strict-Transport-Security", "max-age=31536000; includeSubDomains"],
  ])("ustawia %s", (name, value) => {
    expect(headerValue(name)).toBe(value);
  });

  it.each([
    "default-src 'self'",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
  ])("CSP zawiera %s", (directive) => {
    expect(headerValue("Content-Security-Policy")?.split("; ")).toContain(directive);
  });

  it("nie pozwala wykonywać tekstu jako kodu poza trybem deweloperskim", () => {
    expect(headerValue("Content-Security-Policy")).not.toContain("unsafe-eval");
    expect(headerValue("Content-Security-Policy", true)).toContain("unsafe-eval");
  });

  it("nie wymusza HTTPS w trybie deweloperskim", () => {
    expect(headerValue("Strict-Transport-Security", true)).toBeUndefined();
  });
});
