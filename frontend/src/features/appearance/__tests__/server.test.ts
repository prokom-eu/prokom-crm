import { afterEach, describe, expect, it, vi } from "vitest";

import { USUAL_LOOK } from "../lib/preferences";
import { readPreferences } from "../server";

const incoming = new Headers({
  cookie: "sessionid=abc; csrftoken=def",
  host: "panel.example.test",
  "x-forwarded-proto": "https",
  "x-real-ip": "203.0.113.7",
  authorization: "nie dla API",
});
vi.mock("next/headers", () => ({ headers: () => Promise.resolve(incoming) }));

const chosen = { ...USUAL_LOOK, theme: "dark", palette: "north" };

function stubApi(answer: () => Promise<Response>) {
  const fetchStub = vi.fn<typeof fetch>(answer);
  vi.stubGlobal("fetch", fetchStub);
  vi.stubEnv("API_INTERNAL_ORIGIN", "http://api.internal:8000");
  return fetchStub;
}

describe("wygląd czytany przez serwer strony", () => {
  afterEach(() => {
    vi.unstubAllEnvs();
  });

  it("pyta API w imieniu osoby, która otwiera stronę", async () => {
    const fetchStub = stubApi(() => Promise.resolve(Response.json(chosen)));

    expect(await readPreferences()).toEqual(chosen);
    const [address, options] = fetchStub.mock.calls[0] ?? [];
    expect(address).toBe("http://api.internal:8000/api/v1/me/preferences");
    expect(options).toMatchObject({ cache: "no-store", redirect: "error" });
    expect(Object.fromEntries(new Headers(options?.headers))).toEqual({
      cookie: "sessionid=abc; csrftoken=def",
      host: "panel.example.test",
      "x-forwarded-proto": "https",
      "x-real-ip": "203.0.113.7",
    });
  });

  it.each([
    ["nikt się nie zalogował", () => Promise.resolve(Response.json({}, { status: 401 }))],
    ["API nie odpowiada", () => Promise.reject(new TypeError("fetch failed"))],
    ["odpowiedź nie jest danymi", () => Promise.resolve(new Response("<html>"))],
  ])("daje zwykły wygląd, gdy %s", async (_case, answer) => {
    stubApi(answer);

    expect(await readPreferences()).toEqual(USUAL_LOOK);
  });

  it("nie pyta API o osobę bez ciasteczka", async () => {
    const fetchStub = stubApi(() => Promise.resolve(Response.json(chosen)));
    const cookie = incoming.get("cookie") ?? "";
    incoming.delete("cookie");

    expect(await readPreferences()).toEqual(USUAL_LOOK);
    expect(fetchStub).not.toHaveBeenCalled();
    incoming.set("cookie", cookie);
  });

  it("mówi wprost, że serwer nie zna adresu API", async () => {
    stubApi(() => Promise.resolve(Response.json(chosen)));
    vi.stubEnv("API_INTERNAL_ORIGIN", undefined);
    vi.stubEnv("API_ORIGIN", undefined);

    await expect(readPreferences()).rejects.toThrow("API_INTERNAL_ORIGIN");
  });
});
