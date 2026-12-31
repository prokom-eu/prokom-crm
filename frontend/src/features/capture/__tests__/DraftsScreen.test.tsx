import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { Providers } from "@/app/providers";
import { fakeApi, refuse } from "@/features/auth/__tests__/fakeApi";
import { ME } from "@/features/shell/__tests__/openShell";

import { CaptureProvider, useCapture } from "../components/CaptureProvider";
import { DraftsScreen } from "../components/DraftsScreen";
import { SAVE, save, WITH_CAPTURE, write } from "./openCapture";

vi.mock("next/navigation", () => ({ usePathname: () => "/szybko" }));

const LIST = "GET drafts";
const DRAFT = {
  id: "d1",
  version: 1,
  state: "OPEN",
  text: "Pan z pensjonatu chce kamery",
  phone: "600 000 000",
  waits_today: true,
  captured_at: "2026-12-30T09:00:00Z",
  author_id: ME.id,
  author_name: "Anna Testowa",
  holder_id: ME.id,
  holder_name: "Anna Testowa",
  reason: "",
  result: null,
  files: [{ id: "f1", name: "wizytowka.jpg", media_type: "image/jpeg" }],
  missing: ["CONTACT"],
  nips: ["1234563218"],
  phones: ["+48600000000"],
  customers: [{ id: "k1", name: "Pensjonat Zmyślony" }],
};
const page = (...drafts: object[]) => ({ drafts, has_more: false });

/** Przycisk z ramy panelu. */
function Opener() {
  const { canCapture, open } = useCapture();
  return (
    canCapture && (
      <button
        onClick={() => {
          open();
        }}
      >
        Szybki zapis
      </button>
    )
  );
}

function openDrafts(answers: Parameters<typeof fakeApi>[0] = {}) {
  const api = fakeApi({
    "GET menu": WITH_CAPTURE,
    "GET auth/me": ME,
    [LIST]: page(DRAFT),
    ...answers,
  });
  render(
    <Providers>
      <CaptureProvider>
        <Opener />
        <DraftsScreen />
      </CaptureProvider>
    </Providers>,
  );
  return api;
}

const drafts = async () => within(await screen.findByRole("list", { name: "Do uzupełnienia" }));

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

  it("pusta mówi, że nic nie czeka, a bez prawa nie ma ekranu", async () => {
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
