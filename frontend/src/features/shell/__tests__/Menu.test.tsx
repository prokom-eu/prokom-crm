import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { USUAL_LOOK } from "@/features/appearance/lib/preferences";
import { refuse } from "@/features/auth/__tests__/fakeApi";
import { MENU } from "@/features/menu/__tests__/menuSample";

import { openShell } from "./openShell";

let pathname = "/klienci/7";
vi.mock("next/navigation", () => ({
  usePathname: () => pathname,
  useRouter: () => ({ push: vi.fn() }),
}));

const inMenu = () => within(screen.getByRole("navigation", { name: "Menu" }));
const links = () =>
  inMenu()
    .getAllByRole("link")
    .map((link) => link.getAttribute("href"));
const handle = () => screen.getByRole("separator", { name: "Szerokość menu" });
const width = () => document.documentElement.style.getPropertyValue("--menu-width");
const saved = (change: object) => ({ ...USUAL_LOOK, ...change });

describe("menu", () => {
  beforeEach(() => {
    pathname = "/klienci/7";
  });

  it("pokazuje strony obszaru, w którym jest osoba, i zaznacza otwartą", async () => {
    openShell();

    expect(await inMenu().findByRole("link", { name: "Klienci" })).toHaveAttribute(
      "aria-current",
      "page",
    );
    expect(inMenu().getByRole("link", { name: "Oferty" })).not.toHaveAttribute("aria-current");
    expect(inMenu().queryByRole("link", { name: "Sprawy" })).not.toBeInTheDocument();
  });

  it("nie ma pozycji, której nie oddało API", async () => {
    const [today, sales] = MENU.areas;
    openShell({ "GET menu": { areas: [{ ...sales, items: sales?.items.slice(0, 1) }] } });

    await inMenu().findByRole("link", { name: "Klienci" });
    expect(links()).not.toContain("/oferty");
    expect(screen.queryByRole("button", { name: today?.name ?? "" })).not.toBeInTheDocument();
  });

  it("osobie bez modułów mówi, dlaczego jest puste", async () => {
    openShell({ "GET menu": { areas: [] } });

    expect(await screen.findByText(/Nie masz jeszcze włączonych modułów/)).toBeInTheDocument();
  });

  it("po kłopocie z API pozwala spróbować jeszcze raz", async () => {
    openShell({ "GET menu": [refuse(404, "error"), MENU] });

    fireEvent.click(await screen.findByRole("button", { name: "Wczytaj menu ponownie" }));

    expect(await inMenu().findByRole("link", { name: "Klienci" })).toBeInTheDocument();
  });

  it("obszar zmienia kliknięcie oraz Alt z cyfrą", async () => {
    openShell();

    fireEvent.click(await screen.findByRole("button", { name: "Dziś" }));
    expect(inMenu().getByRole("link", { name: "Sprawy" })).toBeInTheDocument();
    fireEvent.keyDown(document.body, { key: "2", code: "Digit2", altKey: true });
    expect(inMenu().getByRole("link", { name: "Oferty" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Sprzedaż" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
  });

  it("szerokość zmienia klawiatura, w granicach, z jednym zapisem na koniec", async () => {
    const api = openShell({ "PUT me/preferences": saved({ menu_width: 360 }) });
    await inMenu().findByRole("link", { name: "Klienci" });

    fireEvent.keyDown(handle(), { key: "ArrowRight" });
    fireEvent.keyDown(handle(), { key: "ArrowRight" });
    expect(width()).toBe("360px");
    expect(handle()).toHaveAttribute("aria-valuenow", "360");
    fireEvent.keyUp(handle(), { key: "ArrowRight" });

    await waitFor(() => {
      expect(api.bodies("PUT me/preferences")).toEqual([{ menu_width: 360 }]);
    });
  });

  it.each([
    ["End", 520],
    ["Home", 280],
  ])("klawisz %s ustawia skrajną szerokość", async (key, expected) => {
    openShell({ "PUT me/preferences": saved({ menu_width: expected }) });
    await inMenu().findByRole("link", { name: "Klienci" });

    fireEvent.keyDown(handle(), { key });
    fireEvent.keyDown(handle(), { key: expected === 520 ? "ArrowRight" : "ArrowLeft" });

    expect(width()).toBe(`${String(expected)}px`);
  });

  it("dwa kliknięcia uchwytu przywracają zwykłą szerokość", async () => {
    const api = openShell(
      { "PUT me/preferences": saved({ menu_width: 340 }) },
      saved({ menu_width: 500 }),
    );
    await inMenu().findByRole("link", { name: "Klienci" });

    fireEvent.doubleClick(handle());

    await waitFor(() => {
      expect(api.bodies("PUT me/preferences")).toEqual([{ menu_width: 340 }]);
    });
  });

  it("Ctrl B zwija menu, ale nie podczas pisania", async () => {
    vi.stubGlobal("matchMedia", () => ({
      matches: true,
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
    }));
    const api = openShell({ "PUT me/preferences": saved({ menu_collapsed: true }) });
    await inMenu().findByRole("link", { name: "Klienci" });

    fireEvent.keyDown(screen.getByLabelText("Pole na ekranie"), { key: "b", ctrlKey: true });
    expect(document.documentElement).toHaveAttribute("data-menu", "open");
    fireEvent.keyDown(document.body, { key: "b", ctrlKey: true });

    await waitFor(() => {
      expect(document.documentElement).toHaveAttribute("data-menu", "collapsed");
    });
    expect(api.bodies("PUT me/preferences")).toEqual([{ menu_collapsed: true }]);
  });
});
