import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import LoginPage from "@/app/(zespol)/(wejscie)/logowanie/page";
import { Providers } from "@/app/providers";

import { fakeApi } from "./fakeApi";

const incoming = new Headers();
vi.mock("next/headers", () => ({ headers: () => Promise.resolve(incoming) }));
vi.mock("next/navigation", async (original) => ({
  ...(await original()),
  redirect: (address: string) => {
    throw new Error(`redirect ${address}`);
  },
}));

async function openPage(state: string, query: Record<string, string> = {}) {
  fakeApi({
    "GET auth/session": { state, methods: ["totp"] },
    "POST auth/enrollment/totp": { secret: "ABCDEFGH", uri: "otpauth://totp/proba" },
  });
  // Serwer strony pyta adresem i nagłówkami, a nie gotowym żądaniem jak przeglądarka.
  const answer = globalThis.fetch;
  vi.stubGlobal("fetch", (input: RequestInfo | URL, init?: RequestInit) =>
    answer(new Request(input, init)),
  );
  render(<Providers>{await LoginPage({ searchParams: Promise.resolve(query) })}</Providers>);
}

describe("strona logowania", () => {
  beforeEach(() => {
    vi.stubEnv("API_INTERNAL_ORIGIN", "http://api.internal:8000");
    incoming.set("cookie", "sessionid=abc");
  });

  it("zalogowaną osobę prowadzi dalej, ale tylko w głąb panelu", async () => {
    await expect(openPage("logged_in", { powrot: "/wyglad" })).rejects.toThrow("redirect /wyglad");
    await expect(openPage("logged_in", { powrot: "//zly.example.test" })).rejects.toThrow(
      /redirect \/$/,
    );
  });

  it("po odświeżeniu wraca do kroku, na którym ktoś był", async () => {
    await openPage("second_factor");

    expect(screen.getByRole("heading", { name: "Kod z aplikacji" })).toBeVisible();
  });

  it("po końcu sesji mówi, co się stało", async () => {
    await openPage("anonymous", { powod: "koniec-sesji" });

    expect(screen.getByText(/Sesja się skończyła/)).toBeVisible();
    expect(screen.getByLabelText("Hasło")).toBeVisible();
  });
});
