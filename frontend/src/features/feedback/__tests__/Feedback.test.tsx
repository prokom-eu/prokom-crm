import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { fakeApi, refuse } from "@/features/auth/__tests__/fakeApi";
import { openShell } from "@/features/shell/__tests__/openShell";

import { sendFeedback } from "../api";

vi.mock("next/navigation", () => ({
  usePathname: () => "/wyglad",
  useRouter: () => ({ push: vi.fn() }),
}));

const dialog = () => screen.getByRole("dialog", { name: "Uwaga do tego ekranu" });
const write = (value: string) => {
  fireEvent.change(within(dialog()).getByLabelText("Co przeszkadza albo czego brakuje?"), {
    target: { value },
  });
};
const send = () => {
  fireEvent.click(within(dialog()).getByRole("button", { name: "Wyślij uwagę" }));
};
function openDialog() {
  const [button] = screen.getAllByRole("button", { name: "Uwaga" });
  if (button) fireEvent.click(button);
}

describe("przycisk „Uwaga”", () => {
  it("wysyła tekst z nazwą ekranu, zamyka okno i dziękuje", async () => {
    const api = openShell({ "POST feedback": { id: "1" } });
    openDialog();

    write("Za małe litery");
    send();

    expect(await screen.findByText(/Dziękujemy/)).toBeInTheDocument();
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(api.bodies("POST feedback")).toEqual([{ screen: "/wyglad", text: "Za małe litery" }]);
  });

  it.each(["/klienci/Żółty%20dom", "/plik.txt", `/${"a".repeat(300)}`])(
    "z adresu, którego API nie przyjmie, też dochodzi: %s",
    async (screen) => {
      const api = fakeApi({ "POST feedback": { id: "1" } });

      await sendFeedback({ screen, text: "Nic tu nie ma", key: "k1" });

      expect(api.bodies("POST feedback")).toEqual([
        { screen: "/nieznany-adres", text: "Nic tu nie ma" },
      ]);
    },
  );

  it("samych spacji nie wysyła", () => {
    const api = openShell();
    openDialog();
    write("   ");
    send();

    expect(api.bodies("POST feedback")).toEqual([]);
  });

  it("zamknięcie przez pomyłkę nie kasuje tekstu", () => {
    openShell();
    openDialog();
    write("Za małe litery");
    fireEvent.keyDown(dialog(), { key: "Escape" });
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    openDialog();

    expect(within(dialog()).getByRole("textbox")).toHaveValue("Za małe litery");
  });

  it("zamknięcie okna w trakcie wysyłki nie robi z jednej uwagi dwóch", async () => {
    const api = openShell({ "POST feedback": [refuse(500, "error"), { id: "1" }] });
    openDialog();
    write("Za małe litery");
    send();
    fireEvent.keyDown(dialog(), { key: "Escape" });
    openDialog();
    await within(dialog()).findByRole("alert");
    send();
    await screen.findByText(/Dziękujemy/);

    const [first, second] = api.keys("POST feedback");
    expect(second).toBe(first);
  });

  it("odpowiedź na jedną uwagę nie kasuje następnej, którą ktoś już pisze", async () => {
    openShell({ "POST feedback": { id: "1" } });
    openDialog();
    write("Za małe litery");
    send();
    write("Brakuje przycisku");

    await screen.findByText(/Dziękujemy/);
    expect(within(dialog()).getByRole("textbox")).toHaveValue("Brakuje przycisku");
  });

  it("ta sama uwaga wysłana drugi raz po sukcesie to nowa uwaga", async () => {
    const api = openShell({ "POST feedback": { id: "1" } });
    for (const times of [1, 2]) {
      openDialog();
      write("Za małe litery");
      send();
      await waitFor(() => {
        expect(api.keys("POST feedback")).toHaveLength(times);
        expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
      });
    }

    expect(new Set(api.keys("POST feedback")).size).toBe(2);
  });

  it("po kłopocie zostawia tekst, a ponowienie ma ten sam klucz", async () => {
    const api = openShell({ "POST feedback": [refuse(500, "error"), { id: "1" }] });
    openDialog();
    write("Za małe litery");
    send();

    await within(dialog()).findByRole("alert");
    expect(within(dialog()).getByRole("textbox")).toHaveValue("Za małe litery");
    send();
    await waitFor(() => {
      expect(api.keys("POST feedback")).toHaveLength(2);
    });

    const [first, second] = api.keys("POST feedback");
    expect(first).toMatch(/^[\da-f-]{36}$/);
    expect(second).toBe(first);
  });
});
