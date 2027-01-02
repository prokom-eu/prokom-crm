import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { readOffer } from "../server";
import { offer } from "./offer";

const incoming = new Headers({
  cookie: "sessionid=abc",
  authorization: "nie dla API",
  host: "panel.example.test",
  "x-forwarded-proto": "https",
  "x-real-ip": "203.0.113.7",
});
vi.mock("next/headers", () => ({ headers: () => Promise.resolve(incoming) }));

const TOKEN = "a".repeat(43);

function stubApi(answer: () => Promise<Response>) {
  const fetchStub = vi.fn<typeof fetch>(answer);
  vi.stubGlobal("fetch", fetchStub);
  return fetchStub;
}

const problem = (status: number, code: string, more = {}) =>
  Promise.resolve(Response.json({ status, code, title: code, ...more }, { status }));

describe("oferta czytana przez serwer strony", () => {
  beforeEach(() => {
    vi.stubEnv("API_INTERNAL_ORIGIN", "http://api.internal:8000");
    vi.spyOn(console, "error").mockImplementation(() => undefined);
  });
  afterEach(() => {
    vi.unstubAllEnvs();
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
  });

  it("podaje token w nagłówku, a nie w adresie, i nie podaje ciasteczek", async () => {
    const fetchStub = stubApi(() => Promise.resolve(Response.json(offer())));

    expect(await readOffer(TOKEN)).toEqual({ kind: "offer", offer: offer() });
    const [address, options] = fetchStub.mock.calls[0] ?? [];
    expect(address).toBe("http://api.internal:8000/api/public/v1/offer");
    expect(options).toMatchObject({ cache: "no-store", redirect: "error" });
    expect(Object.fromEntries(new Headers(options?.headers))).toEqual({
      host: "panel.example.test",
      "x-forwarded-proto": "https",
      "x-offer-token": TOKEN,
      "x-real-ip": "203.0.113.7",
    });
  });

  it.each(["", "krótki", `${TOKEN}a`, `${TOKEN.slice(1)}%0A`])(
    "o „%s” nawet nie pyta, bo to nie jest link",
    async (token) => {
      const fetchStub = stubApi(() => Promise.resolve(Response.json(offer())));

      expect(await readOffer(token)).toEqual({ kind: "unknown" });
      expect(fetchStub).not.toHaveBeenCalled();
    },
  );

  it.each([
    [
      "termin minął",
      () => problem(410, "offer_link_expired", { valid_until: "2027-01-31", phone: "600" }),
      { kind: "expired", validUntil: "2027-01-31", phone: "600", hasNewer: false },
    ],
    [
      "klient odmówił, a potem dostał nowszą",
      () => problem(410, "offer_link_over", { phone: "600", has_newer: true }),
      { kind: "expired", validUntil: null, phone: "600", hasNewer: true },
    ],
    ["nie ma takiej", () => problem(404, "offer_link_unknown"), { kind: "unknown" }],
    ["oferty są wyłączone", () => problem(404, "not_found"), { kind: "down" }],
    ["za dużo prób", () => problem(429, "too_many_attempts"), { kind: "busy" }],
    ["API ma awarię", () => problem(503, "unavailable"), { kind: "down" }],
    ["odpowiada coś innego", () => Promise.resolve(new Response("<html>")), { kind: "down" }],
    ["API milczy", () => Promise.reject(new TypeError("fetch failed")), { kind: "down" }],
  ])("%s", async (_, answer, expected) => {
    stubApi(answer);

    expect(await readOffer(TOKEN)).toEqual(expected);
  });

  it.each([
    [() => problem(503, "unavailable"), "offer_page_failed 503"],
    [() => Promise.reject(new TypeError("fetch failed")), "offer_page_failed TypeError"],
  ])("awaria zostawia ślad, ale bez tokenu", async (answer, trace) => {
    const log = vi.spyOn(console, "error").mockImplementation(() => undefined);
    stubApi(answer);

    await readOffer(TOKEN);

    expect(log.mock.calls).toEqual([[trace]]);
  });

  it("nie przemilcza, że serwer nie zna adresu API", async () => {
    vi.stubEnv("API_INTERNAL_ORIGIN", undefined);
    vi.stubEnv("API_ORIGIN", undefined);

    await expect(readOffer(TOKEN)).rejects.toThrow("API_INTERNAL_ORIGIN");
  });
});
