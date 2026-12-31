import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { ME, openShell } from "@/features/shell/__tests__/openShell";

import { goOffline, noNetwork, openCapture, openPanel, SAVE, save, write } from "./openCapture";

vi.mock("next/navigation", () => ({
  usePathname: () => "/sprawy",
  useRouter: () => ({ push: vi.fn() }),
}));

const TEXT = "Kto i czego potrzebuje";
const photo = (name = "image.jpg", size = 10) => {
  const file = new File(["x"], name, { type: "image/jpeg" });
  Object.defineProperty(file, "size", { value: size });
  return file;
};
const pick = (label: string, ...files: File[]) => {
  fireEvent.change(screen.getByLabelText(label), { target: { files } });
};
const waitsNote = () => screen.queryByText(/czekają na wysłanie/);

describe("okno Szybkiego zapisu", () => {
  it("dwa dotknięcia i tekst wystarczą, a pole od razu czeka na pisanie", async () => {
    const api = openPanel();
    const dialog = await openCapture();
    expect(dialog.getByLabelText(TEXT)).toHaveFocus();

    write(TEXT, "Pan z pensjonatu chce kamery");
    save();

    expect(await screen.findByText(/^Zapisane\. Dokończysz/)).toBeVisible();
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    await waitFor(() => {
      expect(api.bodies(SAVE)).toEqual([
        {
          text: "Pan z pensjonatu chce kamery",
          phone: "",
          waits_today: false,
          captured_at: expect.stringMatching(/^\d{4}-.+Z$/) as string,
        },
      ]);
    });
    expect(api.keys(SAVE)[0]).toBeTruthy();
  });

  it("dołącza zdjęcie z aparatu, każde z własnym kluczem", async () => {
    const api = openPanel({ "POST files": [{ id: "f1" }, { id: "f2" }] });
    await openCapture();
    pick("Zrób zdjęcie", photo());
    pick("Zrób zdjęcie", photo());

    save();

    await waitFor(() => {
      expect(api.bodies("POST files")).toHaveLength(2);
    });
    expect(new Set(api.keys("POST files")).size).toBe(2);
    expect(api.bodies(SAVE)).toHaveLength(1);
  });

  it("za duży plik odrzuca od razu, a dodany można usunąć", async () => {
    openPanel();
    const dialog = await openCapture();
    pick("Dodaj plik", photo("maly.jpg"), photo("wielki.jpg", 21 * 1024 * 1024));

    expect(dialog.getByRole("alert")).toHaveTextContent("wielki.jpg ma ponad 20 MB");
    fireEvent.click(dialog.getByRole("button", { name: "Usuń maly.jpg" }));

    expect(dialog.queryByText("maly.jpg")).not.toBeInTheDocument();
  });

  it("pustego nie zapisuje, a zamknięte okno pamięta tekst", async () => {
    const api = openPanel();
    const dialog = await openCapture();
    save();
    expect(dialog.getByRole("alert")).toHaveTextContent("Napisz choć słowo");

    write(TEXT, "Zaczęte");
    expect(dialog.queryByRole("alert")).not.toBeInTheDocument();
    fireEvent.click(dialog.getByRole("button", { name: "Zamknij" }));
    await openCapture();

    expect(screen.getByLabelText(TEXT)).toHaveValue("Zaczęte");
    expect(api.bodies(SAVE)).toEqual([]);
  });

  it("nie ma go bez prawa albo z wyłączonym klockiem", async () => {
    openShell();

    await screen.findByRole("button", { name: "Sprzedaż" });
    expect(screen.queryByRole("button", { name: "Szybki zapis" })).not.toBeInTheDocument();
  });
});

describe("bez zasięgu", () => {
  it("zapis czeka, mówi o tym i po powrocie sieci wysyła się sam, raz", async () => {
    const api = openPanel({
      "GET auth/me": [ME, noNetwork, ME, ME, ME],
      [SAVE]: [{ id: "d1" }],
    });
    await openCapture();
    const comeBack = goOffline();
    write("Numer telefonu", "600 000 000");
    save();

    expect(await screen.findByText(/Nie ma internetu.*Szybki zapis działa/)).toBeVisible();
    expect(await screen.findByText("Zapisy, które czekają na wysłanie: 1")).toBeVisible();
    expect(screen.getByRole("link", { name: "Zobacz" })).toHaveAttribute("href", "/szybko");
    expect(api.bodies(SAVE)).toEqual([]);

    comeBack();

    await waitFor(() => {
      expect(waitsNote()).not.toBeInTheDocument();
    });
    expect(api.bodies(SAVE)).toEqual([expect.objectContaining({ phone: "600 000 000" })]);
  });

  it("gdy przeglądarka nic nie zachowa, prosi, żeby nie zamykać strony", async () => {
    openPanel({ "GET auth/me": [ME, noNetwork] });
    await openCapture();
    const comeBack = goOffline();
    write(TEXT, "Kamery");
    save();

    expect(await screen.findByText(/nie zamykaj tej strony/)).toBeVisible();
    comeBack();
  });
});

describe("pasek u góry", () => {
  const bar = () => screen.getByRole("combobox");
  const type = (value: string) => {
    fireEvent.change(bar(), { target: { value } });
  };

  it("tekst, który do niczego nie pasuje, staje się nową sprawą", async () => {
    openPanel();
    await within(screen.getByRole("navigation", { name: "Skróty" })).findByRole("button");
    fireEvent.focus(bar());
    type("Hotel chce kamery");
    expect(screen.getByRole("option")).toHaveTextContent("Nowa sprawa: Hotel chce kamery");

    fireEvent.keyDown(bar(), { key: "Enter" });

    expect(await screen.findByLabelText(TEXT)).toHaveValue("Hotel chce kamery");
  });

  it("gdy coś pasuje, nie zasłania tego", async () => {
    openPanel();
    await within(screen.getByRole("navigation", { name: "Skróty" })).findByRole("button");
    fireEvent.focus(bar());

    type("oferty");

    expect(screen.getAllByRole("option")).toHaveLength(1);
    expect(screen.queryByText(/Nowa sprawa/)).not.toBeInTheDocument();
  });
});
