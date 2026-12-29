import { focusManager, onlineManager } from "@tanstack/react-query";
import { act, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { Providers } from "@/app/providers";
import { fakeApi } from "@/features/auth/__tests__/fakeApi";
import { MENU } from "@/features/menu/__tests__/menuSample";
import { leaveTo } from "@/shared/navigation";

import { Shell } from "../components/Shell";
import { ME } from "./openShell";

let pathname = "/";
vi.mock("next/navigation", () => ({
  usePathname: () => pathname,
  useRouter: () => ({ push: vi.fn() }),
}));
vi.mock("@/shared/navigation", () => ({ leaveTo: vi.fn() }));

const panel = () => (
  <Providers>
    <Shell>treść</Shell>
  </Providers>
);
function comeBackToTab() {
  act(() => {
    focusManager.setFocused(false);
    focusManager.setFocused(true);
  });
}

describe("sesja w otwartej karcie", () => {
  beforeEach(() => {
    pathname = "/";
    vi.mocked(leaveTo).mockClear();
  });

  it("każde przejście do innego ekranu pyta API, więc osoba przy pracy się nie wyloguje", async () => {
    const api = fakeApi({ "GET menu": MENU, "GET auth/me": ME });
    const { rerender } = render(panel());
    await screen.findByRole("button", { name: "Sprzedaż" });
    expect(api.bodies("GET menu")).toHaveLength(1);

    pathname = "/klienci";
    rerender(panel());

    await waitFor(() => {
      expect(api.bodies("GET menu")).toHaveLength(2);
    });
  });

  it("gdy w drugiej karcie zaloguje się ktoś inny, wczytuje się od nowa", async () => {
    fakeApi({ "GET menu": MENU, "GET auth/me": [ME, { ...ME, id: "2", full_name: "Jan Inny" }] });
    render(panel());
    await screen.findByTitle("Anna Testowa");

    comeBackToTab();

    await waitFor(() => {
      expect(leaveTo).toHaveBeenCalledWith("/");
    });
  });

  it("dwa okna obok siebie: przejście do innego ekranu wykrywa zmianę osoby", async () => {
    fakeApi({ "GET menu": MENU, "GET auth/me": [ME, { ...ME, id: "2", full_name: "Jan Inny" }] });
    const { rerender } = render(panel());
    await screen.findByTitle("Anna Testowa");

    pathname = "/klienci";
    rerender(panel());

    await waitFor(() => {
      expect(leaveTo).toHaveBeenCalledWith("/");
    });
  });

  it("powrót sieci nie pyta API, więc porzucona karta nie przedłuża sesji", async () => {
    const api = fakeApi({ "GET menu": MENU, "GET auth/me": ME });
    render(panel());
    await screen.findByTitle("Anna Testowa");

    act(() => {
      onlineManager.setOnline(false);
      onlineManager.setOnline(true);
    });
    await act(() => new Promise((done) => setTimeout(done, 20)));

    expect(api.bodies("GET auth/me")).toHaveLength(1);
    expect(api.bodies("GET menu")).toHaveLength(1);
  });

  it("tej samej osobie nie przeszkadza", async () => {
    const api = fakeApi({ "GET menu": MENU, "GET auth/me": ME });
    render(panel());
    await screen.findByTitle("Anna Testowa");

    comeBackToTab();

    await waitFor(() => {
      expect(api.bodies("GET auth/me")).toHaveLength(2);
    });
    expect(leaveTo).not.toHaveBeenCalled();
  });
});
