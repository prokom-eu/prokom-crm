import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { api } from "../client";

function clearCookies() {
  for (const name of ["csrftoken", "other"]) document.cookie = `${name}=; max-age=0`;
}

async function sentBy(call: () => Promise<unknown>) {
  const fetchStub = vi.fn<typeof fetch>(() => Promise.resolve(Response.json({})));
  vi.stubGlobal("fetch", fetchStub);
  await call();
  return (fetchStub.mock.calls[0]?.[0] as Request).headers.get("X-CSRFToken");
}

describe("token przeciw podrobionym żądaniom", () => {
  beforeEach(clearCookies);
  afterEach(clearCookies);
  const change = () => api.PUT("/api/v1/me/preferences", { body: { theme: "dark" } });

  it("idzie z każdą zmianą, aktualny w chwili wysłania", async () => {
    document.cookie = "other=1";
    document.cookie = "csrftoken=pierwszy";
    expect(await sentBy(change)).toBe("pierwszy");

    document.cookie = "csrftoken=po-logowaniu";
    expect(await sentBy(change)).toBe("po-logowaniu");
  });

  it("na serwerze firmy ma nazwę z przedrostkiem i ona wygrywa", async () => {
    const cookies = "csrftoken=obcy; __Host-csrftoken=wlasciwy";
    // why: przeglądarka przyjmuje taką nazwę tylko po HTTPS, a testy go nie mają.
    const reading = vi.spyOn(document, "cookie", "get").mockReturnValue(cookies);

    expect(await sentBy(change)).toBe("wlasciwy");
    reading.mockRestore();
  });

  it("nie idzie z samym czytaniem", async () => {
    document.cookie = "csrftoken=token";

    expect(await sentBy(() => api.GET("/api/v1/me/preferences"))).toBeNull();
  });

  it("nie zmyśla tokenu, gdy ciasteczka nie ma", async () => {
    expect(await sentBy(change)).toBeNull();
  });
});
