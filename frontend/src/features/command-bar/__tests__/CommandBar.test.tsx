import { fireEvent, screen, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { openShell } from "@/features/shell/__tests__/openShell";

const push = vi.fn();
vi.mock("next/navigation", () => ({
  usePathname: () => "/",
  useRouter: () => ({ push }),
}));

const bar = () => screen.getByRole("combobox", { name: "Przejdź do ekranu" });
/** Tekst bez podpowiedzi dla oka, których czytnik ekranu nie czyta. */
function read(option: HTMLElement) {
  const copy = option.cloneNode(true) as HTMLElement;
  for (const hint of copy.querySelectorAll("[aria-hidden]")) hint.remove();
  return copy.textContent;
}
const options = () => within(screen.getByRole("listbox")).getAllByRole("option").map(read);
const selected = () => read(screen.getByRole("option", { selected: true }));
const type = (value: string) => {
  fireEvent.change(bar(), { target: { value } });
};
const press = (key: string) => {
  fireEvent.keyDown(bar(), { key });
};
async function openBar() {
  const field = screen.getByLabelText("Pole na ekranie");
  await screen.findByRole("button", { name: "Sprzedaż" });
  field.focus();
  fireEvent.keyDown(field, { key: "k", ctrlKey: true });
  return field;
}

describe("pasek", () => {
  beforeEach(() => {
    push.mockClear();
  });

  it("Ctrl K otwiera go z listą ekranów osoby", async () => {
    openShell();
    await openBar();

    expect(bar()).toHaveFocus();
    expect(bar()).toHaveAttribute("aria-expanded", "true");
    expect(options()).toEqual([
      "Przegląd dniaDziś",
      "SprawyDziś",
      "KlienciSprzedaż",
      "OfertySprzedaż",
      "Moje konto",
      "Wygląd",
      "Wyślij uwagę",
    ]);
  });

  it("strzałki wybierają w kółko, Enter przechodzi", async () => {
    openShell();
    await openBar();

    expect(selected()).toContain("Przegląd dnia");
    press("ArrowUp");
    expect(selected()).toContain("Wyślij uwagę");
    press("ArrowDown");
    press("ArrowDown");
    expect(selected()).toContain("Sprawy");
    expect(bar().getAttribute("aria-activedescendant")).toBe(
      screen.getByRole("option", { selected: true }).id,
    );
    press("Enter");

    expect(push).toHaveBeenCalledWith("/sprawy");
    expect(screen.queryByRole("listbox")).not.toBeInTheDocument();
  });

  it.each([
    ["wyglad", "Wygląd"],
    ["ŚL UW", "Wyślij uwagę"],
    ["sprzed", "KlienciSprzedaż"],
    ["konto", "Moje konto"],
  ])("znajduje bez polskich znaków i po kawałku: %s", async (text, expected) => {
    openShell();
    await openBar();

    type(text);

    expect(options()[0]).toBe(expected);
  });

  it("gdy nic nie pasuje, mówi to i Enter nic nie robi", async () => {
    openShell();
    await openBar();

    type("faktura 12");
    press("Enter");

    expect(screen.getByRole("status")).toHaveTextContent("Nie ma takiego ekranu");
    expect(push).not.toHaveBeenCalled();
  });

  it("Escape zamyka i oddaje fokus tam, gdzie był", async () => {
    openShell();
    const field = await openBar();

    type("kli");
    press("Escape");

    expect(field).toHaveFocus();
    expect(bar()).toHaveValue("");
    expect(screen.queryByRole("listbox")).not.toBeInTheDocument();
  });

  it("kliknięcie wyniku też przechodzi", async () => {
    openShell();
    await openBar();

    fireEvent.click(screen.getByRole("option", { name: /Oferty/ }));

    expect(push).toHaveBeenCalledWith("/oferty");
  });

  it("obok pola są cztery pierwsze ekrany osoby, bez startu", async () => {
    openShell();

    const shortcuts = await screen.findByRole("navigation", { name: "Najczęstsze ekrany" });
    const names = within(shortcuts)
      .getAllByRole("link")
      .map((link) => link.textContent);
    expect(names).toEqual(["Sprawy", "Klienci", "Oferty"]);
  });
});
