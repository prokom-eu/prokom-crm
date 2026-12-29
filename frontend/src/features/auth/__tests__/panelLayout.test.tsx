import { render, screen } from "@testing-library/react";
import type { ReactNode } from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import PanelLayout from "@/app/(zespol)/(panel)/layout";
import { Providers } from "@/app/providers";

// Rama ma własne testy w `features/shell`.
vi.mock("@/features/shell/components/Shell", () => ({
  Shell: ({ children }: { children: ReactNode }) => children,
}));
const incoming = new Headers();
vi.mock("next/headers", () => ({ headers: () => Promise.resolve(incoming) }));
vi.mock("next/navigation", async (original) => ({
  ...(await original()),
  redirect: (address: string) => {
    throw new Error(`redirect ${address}`);
  },
}));

async function openPanel(answer: () => Promise<Response>) {
  vi.stubGlobal("fetch", vi.fn<typeof fetch>(answer));
  render(<Providers>{await PanelLayout({ children: <p>Treść panelu</p> })}</Providers>);
}
const session = (state: string) => () => Promise.resolve(Response.json({ state, methods: [] }));

describe("wejście do panelu", () => {
  beforeEach(() => {
    vi.stubEnv("API_INTERNAL_ORIGIN", "http://api.internal:8000");
    incoming.set("cookie", "sessionid=abc");
    incoming.set("x-panel-address", "/wyglad");
  });

  it("jest otwarte dla zalogowanej osoby", async () => {
    await openPanel(session("logged_in"));

    expect(screen.getByText("Treść panelu")).toBeVisible();
  });

  it.each(["anonymous", "second_factor", "enrollment"])(
    "przy stanie %s prowadzi do logowania i pamięta miejsce",
    async (state) => {
      await expect(openPanel(session(state))).rejects.toThrow(
        "redirect /logowanie?powrot=%2Fwyglad",
      );
    },
  );

  it("bez ciasteczka sesji też prowadzi do logowania", async () => {
    incoming.delete("cookie");

    await expect(openPanel(session("logged_in"))).rejects.toThrow("redirect /logowanie");
  });

  it.each([
    ["API nie odpowiada", () => Promise.reject(new TypeError("fetch failed"))],
    ["API ma awarię", () => Promise.resolve(Response.json({}, { status: 503 }))],
    ["odpowiedź jest niezrozumiała", () => Promise.resolve(Response.json(null))],
  ])("nie pokazuje treści, gdy %s", async (_case, answer) => {
    await openPanel(answer);

    expect(screen.queryByText("Treść panelu")).not.toBeInTheDocument();
    expect(screen.getByRole("heading", { name: /System nie odpowiada/ })).toBeVisible();
  });
});
