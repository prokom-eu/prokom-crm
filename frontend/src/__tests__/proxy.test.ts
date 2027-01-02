import { NextRequest } from "next/server";
import { describe, expect, it } from "vitest";

import { config, proxy } from "../proxy";

function open(path: string, headers: Record<string, string> = {}) {
  const response = proxy(new NextRequest(`https://panel.example.test${path}`, { headers }));
  return {
    policy: response.headers.get("Content-Security-Policy") ?? "",
    passedOn: (name: string) => response.headers.get(`x-middleware-request-${name}`),
  };
}

const scripts = (policy: string) =>
  policy.split("; ").find((directive) => directive.startsWith("script-src")) ?? "";

describe("Strefa pod adresem przepisanym z kartki", () => {
  const leadsTo = (path: string) =>
    proxy(new NextRequest(`https://panel.example.test${path}`)).headers.get("Location");

  it.each([
    ["/Strefa", "/strefa"],
    ["/STREFA/oferta/Ab1?k=1", "/strefa/oferta/Ab1?k=1"],
    ["/Oferta/Ab1", "/oferta/Ab1"],
  ])("%s prowadzi do %s, a nie do logowania pracowników", (path, address) => {
    expect(leadsTo(path)).toBe(`https://panel.example.test${address}`);
  });

  it.each(["/strefa", "/strefa/Oferta", "/oferta/Ab1", "/oferty", "/strefakibica", "/"])(
    "%s zostaje",
    (path) => {
      expect(leadsTo(path)).toBeNull();
    },
  );
});

describe("polityka skryptów na każdej stronie", () => {
  it("dopuszcza tylko skrypty z kodem jednorazowym", () => {
    const { policy } = open("/");

    expect(scripts(policy)).toMatch(/'nonce-[\w+/=-]{22,}'/);
    expect(scripts(policy)).not.toContain("unsafe-inline");
    expect(scripts(policy)).not.toContain("unsafe-eval");
  });

  it("daje każdemu wejściu inny kod", () => {
    expect(open("/").policy).not.toBe(open("/").policy);
  });

  it("podaje Next ten sam kod, a nie ten, który przysłała przeglądarka", () => {
    const answer = open("/", { "Content-Security-Policy": "script-src 'nonce-obcy'" });

    expect(answer.passedOn("content-security-policy")).toBe(answer.policy);
  });

  it("mówi stronie, pod jakim jest adresem, i nie wierzy w tej sprawie przeglądarce", () => {
    const answer = open("/wyglad?a=1", { "x-panel-address": "//zly.example.test" });

    expect(answer.passedOn("x-panel-address")).toBe("/wyglad?a=1");
  });

  it.each([
    ["/", true],
    ["/logowanie", true],
    ["/apison", true],
    ["/api/v1/menu", false],
    ["/_next/static/chunks/a.js", false],
  ])("adres %s: %s", (path, isCovered) => {
    const pattern = new RegExp(`^${config.matcher}$`);

    expect(pattern.test(path)).toBe(isCovered);
  });
});
