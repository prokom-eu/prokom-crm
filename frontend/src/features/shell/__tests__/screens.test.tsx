import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import PanelError from "@/app/(zespol)/(panel)/error";
import PanelNotFound from "@/app/(zespol)/(panel)/not-found";
import { Providers } from "@/app/providers";
import { fakeApi, refuse } from "@/features/auth/__tests__/fakeApi";
import { MENU } from "@/features/menu/__tests__/menuSample";

import { MoreScreen } from "../components/MoreScreen";
import { StartScreen } from "../components/StartScreen";
import { ME } from "./openShell";

const replace = vi.fn();
vi.mock("next/navigation", () => ({ useRouter: () => ({ replace }) }));
/** Menu osoby, która nie ma ekranu „Dziś”. */
const SHOP = { areas: MENU.areas.slice(1) };
const paths = () => screen.getAllByRole("link").map((link) => link.getAttribute("href"));

describe("ekrany ramy", () => {
  it("start wita i prowadzi do ekranów osoby", async () => {
    fakeApi({ "GET menu": SHOP, "GET auth/me": ME });
    render(<StartScreen />, { wrapper: Providers });

    expect(await screen.findByRole("heading", { name: "Dzień dobry, Anna" })).toBeVisible();
    await screen.findByRole("link", { name: "Klienci" });
    expect(paths()).toEqual(["/klienci", "/oferty"]);
    expect(replace).not.toHaveBeenCalled();
  });

  it("start oddaje miejsce ekranowi „Dziś” temu, kto go ma", async () => {
    fakeApi({ "GET menu": MENU, "GET auth/me": ME });
    render(<StartScreen />, { wrapper: Providers });

    await waitFor(() => {
      expect(replace).toHaveBeenCalledWith("/dzis");
    });
  });

  it.each([
    ["Start", StartScreen],
    ["Więcej", MoreScreen],
  ])(
    "%s mówi o awarii menu i pozwala ponowić, bo na telefonie innego miejsca nie ma",
    async (_name, Screen) => {
      fakeApi({ "GET menu": [refuse(404, "error"), SHOP], "GET auth/me": ME });
      render(<Screen />, { wrapper: Providers });

      fireEvent.click(await screen.findByRole("button", { name: "Wczytaj ponownie" }));

      expect(await screen.findByRole("link", { name: "Klienci" })).toBeVisible();
      expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    },
  );

  it("start bez modułów mówi, co dalej, zamiast świecić pustką", async () => {
    fakeApi({ "GET menu": { areas: [] }, "GET auth/me": ME });
    render(<StartScreen />, { wrapper: Providers });

    expect(await screen.findByText("Twoje miejsce jest gotowe")).toBeVisible();
    expect(paths()).toEqual(["/wyglad", "/konto"]);
  });

  it("„Więcej” ma wszystko poza startem, także własne konto", async () => {
    fakeApi({ "GET menu": MENU, "GET auth/me": ME });
    render(<MoreScreen />, { wrapper: Providers });

    await screen.findByRole("link", { name: "Klienci" });
    expect(paths()).toEqual(["/sprawy", "/klienci", "/oferty", "/konto", "/wyglad"]);
    expect(await screen.findByText("anna@example.test")).toBeVisible();
  });

  it("zły adres i brak prawa mówią to samo i dają drogę powrotu", () => {
    render(<PanelNotFound />);

    expect(screen.getByText(/nieaktualny albo nie masz dostępu/)).toBeVisible();
    expect(paths()).toEqual(["/"]);
  });

  it("awarię ekranu da się ponowić", () => {
    const retry = vi.fn();
    render(<PanelError retry={retry} />);

    fireEvent.click(screen.getByRole("button", { name: "Spróbuj ponownie" }));

    expect(retry).toHaveBeenCalledOnce();
  });
});
