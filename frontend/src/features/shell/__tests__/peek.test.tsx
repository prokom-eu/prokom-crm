import { act, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { USUAL_LOOK } from "@/features/appearance/lib/preferences";

import { openShell } from "./openShell";

vi.mock("next/navigation", () => ({
  usePathname: () => "/klienci/7",
  useRouter: () => ({ push: vi.fn() }),
}));

const menu = () => screen.getByRole("navigation", { name: "Menu" });
const isPeeking = () => menu().hasAttribute("data-peeking");
const area = (name: string) => within(menu()).getByRole("button", { name });
const press = (key: string, more: object = {}, on: Element = document.body) =>
  fireEvent.keyDown(on, { key, ...more });

/** Atrapa `matchMedia` mówi „nie pasuje”, więc okno jest wąskie. */
describe("panel wysunięty nad treść w wąskim oknie", () => {
  let api: ReturnType<typeof openShell>;
  beforeEach(async () => {
    api = openShell();
    fireEvent.click(await screen.findByRole("button", { name: "Dziś" }));
    expect(isPeeking()).toBe(true);
  });

  it("chowa go Escape, a fokus wraca na obszar", () => {
    const link = within(menu()).getByRole("link", { name: "Sprawy" });
    link.focus();

    press("Escape", {}, link);

    expect(isPeeking()).toBe(false);
    expect(area("Dziś")).toHaveFocus();
  });

  it("chowa go naciśnięcie obok, ale nie w środku", () => {
    fireEvent.pointerDown(within(menu()).getByRole("link", { name: "Sprawy" }));
    expect(isPeeking()).toBe(true);

    fireEvent.pointerDown(screen.getByLabelText("Pole na ekranie"));
    expect(isPeeking()).toBe(false);
  });

  it("chowa go wyjście fokusem, także skrótem do paska, który by zasłaniał", () => {
    press("k", { ctrlKey: true });

    expect(screen.getByRole("combobox")).toHaveFocus();
    expect(isPeeking()).toBe(false);
  });

  it("chowa go drugie kliknięcie obszaru i wybór strony, nawet już otwartej", () => {
    fireEvent.click(area("Dziś"));
    expect(isPeeking()).toBe(false);

    fireEvent.click(area("Sprzedaż"));
    fireEvent.click(within(menu()).getByRole("link", { name: "Klienci" }));
    expect(isPeeking()).toBe(false);
  });

  it("Ctrl B wysuwa go i chowa, a niczego nie zapisuje", () => {
    press("b", { ctrlKey: true });
    expect(isPeeking()).toBe(false);
    press("b", { ctrlKey: true });

    expect(isPeeking()).toBe(true);
    expect(api.bodies("PUT me/preferences")).toEqual([]);
  });

  it.each([
    ["Alt z cyfrą", { key: "2", code: "Digit2", altKey: true }, "Sprzedaż"],
    ["Ctrl B", { key: "b", ctrlKey: true }, "Dziś"],
  ])("%s przenosi fokus do menu, więc Tab prowadzi do stron", (_name, keys, name) => {
    press("Escape");
    const field = screen.getByLabelText("Pole na ekranie");
    field.focus();

    fireEvent.keyDown(document.body, keys);

    expect(area(name)).toHaveFocus();
    expect(isPeeking()).toBe(true);
  });

  it("prawy Alt, czyli Ctrl i Alt naraz, pisze znak, a nie zmienia obszaru", () => {
    press("2", { code: "Digit2", altKey: true, ctrlKey: true });

    expect(area("Dziś")).toHaveAttribute("aria-pressed", "true");
  });
});

describe("menu schowane", () => {
  it("rozwija je przycisk na szynie, także gdy nie ma jeszcze żadnego modułu", async () => {
    openShell({ "GET menu": { areas: [] } });
    await screen.findByText(/Nie masz jeszcze włączonych modułów/);

    fireEvent.click(screen.getByRole("button", { name: "Rozwiń menu" }));

    expect(isPeeking()).toBe(true);
  });
});

describe("uchwyt szerokości", () => {
  const grab = () => {
    const handle = screen.getByRole("separator", { name: "Szerokość menu" });
    handle.setPointerCapture = vi.fn();
    handle.hasPointerCapture = () => true;
    return handle;
  };

  it.each(["pointerUp", "pointerCancel"] as const)(
    "zapisuje ostatni ruch, nawet gdy koniec (%s) przyjdzie razem z nim",
    async (end) => {
      const api = openShell({ "PUT me/preferences": { ...USUAL_LOOK, menu_width: 480 } });
      const handle = grab();

      // Bez odmalowania pomiędzy: tak działa szybki ruch prawdziwą myszą.
      const events = { pointerUp: "pointerup", pointerCancel: "pointercancel" };
      act(() => {
        const at = (name: string, clientX: number) =>
          handle.dispatchEvent(new MouseEvent(name, { clientX, bubbles: true }));
        at("pointermove", 400);
        at("pointermove", 480);
        at(events[end], 480);
      });

      await waitFor(() => {
        expect(api.bodies("PUT me/preferences")).toEqual([{ menu_width: 480 }]);
      });
    },
  );
});
