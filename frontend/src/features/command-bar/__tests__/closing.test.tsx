import { act, fireEvent, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { openShell } from "@/features/shell/__tests__/openShell";

import { find } from "../lib/find";

vi.mock("next/navigation", () => ({
  usePathname: () => "/",
  useRouter: () => ({ push: vi.fn() }),
}));

const bar = () => screen.getByRole("combobox", { name: "Przejdź do ekranu" });
const isOpen = () => screen.queryByRole("listbox") !== null;
const shortcut = (from: Element = document.body) =>
  fireEvent.keyDown(from, { key: "k", ctrlKey: true });
const scrim = () => {
  const found = document.querySelector(".bg-scrim");
  if (!found) throw new Error("No scrim");
  return found;
};

describe("zamykanie paska", () => {
  it("tło zamyka dopiero kliknięcie, żeby dotknięcie nie trafiło w to, co pod nim", () => {
    openShell();
    shortcut();

    fireEvent.pointerDown(scrim());
    expect(fireEvent.mouseDown(scrim())).toBe(false);
    expect(isOpen()).toBe(true);
    fireEvent.click(scrim());

    expect(isOpen()).toBe(false);
  });

  it("przejście do innego programu go nie zamyka, a do innego pola tak", () => {
    openShell();
    shortcut();

    // Okno traci fokus, ale pole nadal jest aktywnym elementem strony.
    fireEvent.blur(bar());
    expect(isOpen()).toBe(true);
    act(() => {
      screen.getByLabelText("Pole na ekranie").focus();
    });

    expect(isOpen()).toBe(false);
  });

  it("nie pamięta miejsca sprzed poprzedniego otwarcia", () => {
    openShell();
    const field = screen.getByLabelText("Pole na ekranie");
    field.focus();
    shortcut(field);
    bar().blur();

    bar().focus();
    fireEvent.keyDown(bar(), { key: "Escape" });

    expect(field).not.toHaveFocus();
  });

  it("pod otwartym oknem Ctrl K nic nie robi", async () => {
    openShell();
    const [button] = screen.getAllByRole("button", { name: "Uwaga" });
    if (button) fireEvent.click(button);
    const dialog = await screen.findByRole("dialog");

    shortcut(dialog);

    expect(isOpen()).toBe(false);
  });
});

it("nazwy, które zaczynają się od wpisanego tekstu, są pierwsze", () => {
  const entry = (label: string) => ({
    id: label,
    label,
    group: "screens" as const,
    icon: null,
    run: vi.fn(),
  });
  const labels = find([entry("Szybka oferta"), entry("Oferty")], "ofe").map(({ label }) => label);

  expect(labels).toEqual(["Oferty", "Szybka oferta"]);
});
