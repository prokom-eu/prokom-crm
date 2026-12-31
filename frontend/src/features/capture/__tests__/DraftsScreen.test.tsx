import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { refuse } from "@/features/auth/__tests__/fakeApi";

import { SAVE, save, write } from "./openCapture";
import { DRAFT, drafts, LIST, openDrafts, page } from "./openDrafts";

vi.mock("../storage", () => import("./fakeStore"));
vi.mock("next/navigation", () => ({
  usePathname: () => "/szybko",
  useSearchParams: () => new URLSearchParams(),
  useRouter: () => ({ push: vi.fn() }),
}));

describe("lista „Do uzupełnienia”", () => {
  it("pokazuje treść, czego brakuje i co trzeba sprawdzić", async () => {
    openDrafts();

    const list = await drafts();
    expect(list.getByText("Pan z pensjonatu chce kamery")).toBeVisible();
    expect(list.getByText("klient czeka dziś")).toBeVisible();
    expect(list.getByText("Brakuje: kontakt do klienta")).toBeVisible();
    expect(list.getByText("Rozpoznane, sprawdź")).toBeVisible();
    expect(list.getByRole("link", { name: "Pensjonat Zmyślony" })).toHaveAttribute(
      "href",
      "/klienci/k1",
    );
    expect(list.getByRole("link", { name: /600.000.000/ })).toHaveAttribute(
      "href",
      "tel:+48600000000",
    );
    expect(list.getByRole("link", { name: "wizytowka.jpg" })).toHaveAttribute(
      "href",
      "/api/v1/files/f1",
    );
  });

  it("pusta mówi, że nic nie czeka", async () => {
    openDrafts({ [LIST]: page() });
    expect(await screen.findByText("Nic nie czeka na dokończenie.")).toBeVisible();
  });

  it("bez prawa wygląda jak ekran, którego nie ma", async () => {
    openDrafts({ [LIST]: refuse(404, "not_found") });
    expect(await screen.findByText("Nie ma tu takiego ekranu")).toBeVisible();
  });

  it("nowy zapis pojawia się na niej sam", async () => {
    openDrafts({ [LIST]: [page(), page(DRAFT)], [SAVE]: { id: "d1" } });
    fireEvent.click(await screen.findByRole("button", { name: "Szybki zapis" }));
    write("Kto i czego potrzebuje", "Pan z pensjonatu chce kamery");
    save();

    expect((await drafts()).getByText("Pan z pensjonatu chce kamery")).toBeVisible();
  });
});

describe("zapis, którego serwer nie przyjął", () => {
  const TITLE = "Ten szkic jest za długi.";

  async function openRefused(answers: object = {}) {
    const no = refuse(400, "draft_too_long", { title: TITLE });
    const api = openDrafts({ [LIST]: page(), [SAVE]: [no, { id: "d1" }], ...answers });
    fireEvent.click(await screen.findByRole("button", { name: "Szybki zapis" }));
    write("Kto i czego potrzebuje", "Kamery");
    save();
    const waiting = within(await screen.findByRole("list", { name: "Czeka na wysłanie" }));
    expect(await waiting.findByText(TITLE)).toBeVisible();
    return { api, waiting };
  }

  it("zostaje na ekranie z powodem i da się wysłać jeszcze raz z tym samym kluczem", async () => {
    const { api, waiting } = await openRefused();
    expect(waiting.getByText("Kamery")).toBeVisible();

    fireEvent.click(waiting.getByRole("button", { name: "Spróbuj ponownie" }));

    await waitFor(() => {
      expect(screen.queryByText(TITLE)).not.toBeInTheDocument();
    });
    const [first, second] = api.keys(SAVE);
    expect(second).toBe(first);
  });

  it("znika tylko wtedy, gdy ktoś to potwierdzi", async () => {
    const { waiting } = await openRefused();
    fireEvent.click(waiting.getByRole("button", { name: "Usuń z urządzenia" }));
    const dialog = within(screen.getByRole("dialog"));
    expect(dialog.getByText(/nie da się go odzyskać/)).toBeVisible();

    fireEvent.click(dialog.getByRole("button", { name: "Usuń" }));

    await waitFor(() => {
      expect(screen.queryByText("Kamery")).not.toBeInTheDocument();
    });
  });
});
