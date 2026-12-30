import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { done, refuse } from "@/features/auth/__tests__/fakeApi";

import {
  ACCEPTED,
  button,
  column,
  drag,
  HOTEL,
  missing,
  MOVE,
  NIP,
  openCases,
  page,
  press,
  SEARCH,
} from "./openCases";

vi.mock("next/navigation", () => ({
  useSearchParams: () => new URLSearchParams(window.location.search),
}));
beforeEach(() => {
  window.history.replaceState(null, "", "/sprawy");
});
const inColumn = async (name: string) => within(await column(name)).queryByText(HOTEL.title);
const moved = { ...HOTEL, version: 4, stage_id: "b2" };

describe("zmiana etapu", () => {
  it("przeciągnięta karta jest od razu w nowej kolumnie i zostaje tam po zapisie", async () => {
    let finish: (answer: Response) => void = () => undefined;
    const waiting = () => new Promise<Response>((resolve) => (finish = resolve));
    const api = openCases({ [SEARCH]: [page([HOTEL]), page([moved])], [MOVE]: waiting });
    await column("zapytanie");

    drag(HOTEL.title, await column("oferta"));

    await waitFor(async () => {
      expect(await inColumn("oferta")).toBeVisible();
    });
    finish(done());
    await waitFor(() => {
      expect(api.bodies(SEARCH)).toHaveLength(2);
    });
    expect(await inColumn("oferta")).toBeVisible();
    expect(api.bodies(MOVE)).toEqual([{ version: 3, stage_id: "b2", confirmed: [] }]);
  });

  it("niespełniony warunek cofa kartę i mówi, czego brakuje", async () => {
    openCases({ [SEARCH]: page([HOTEL]), [MOVE]: missing(NIP) });
    await column("zapytanie");

    drag(HOTEL.title, await column("oferta"));

    const dialog = within(await screen.findByRole("dialog"));
    expect(dialog.getByText("Dodaj NIP klienta")).toBeVisible();
    expect(
      within(screen.getByRole("group", { name: "zapytanie", hidden: true })).getByText(HOTEL.title),
    ).toBeInTheDocument();
  });

  it("warunek, o którym wie tylko człowiek, da się potwierdzić na miejscu", async () => {
    const api = openCases({ [SEARCH]: page([HOTEL]), [MOVE]: [missing(ACCEPTED), done] });
    await column("zapytanie");
    drag(HOTEL.title, await column("wdrożenie"));
    const dialog = within(await screen.findByRole("dialog"));

    fireEvent.click(dialog.getByRole("checkbox", { name: "Klient zaakceptował ofertę" }));
    fireEvent.click(dialog.getByRole("button", { name: "Przenieś" }));

    expect(await screen.findByText("Etap zmieniony: wdrożenie")).toBeVisible();
    expect(api.bodies(MOVE)[1]).toEqual({
      version: 3,
      stage_id: "b3",
      confirmed: ["HAS_ACCEPTED_OFFER"],
    });
  });

  it("to samo da się zrobić bez myszy: przyciskiem i wyborem etapu", async () => {
    const api = openCases({ [SEARCH]: [page([HOTEL]), page([moved])], [MOVE]: done });
    // jsdom nie daje fokusu klikniętemu przyciskowi, a klawiatura zawsze na nim stoi.
    (await button(`Przenieś: ${HOTEL.title}`)).focus();
    const dialog = await press(`Przenieś: ${HOTEL.title}`);
    expect(dialog.queryByRole("radio", { name: "zapytanie" })).not.toBeInTheDocument();

    fireEvent.click(dialog.getByRole("radio", { name: "oferta" }));
    fireEvent.click(dialog.getByRole("button", { name: "Przenieś" }));

    expect(await screen.findByText("Etap zmieniony: oferta")).toBeVisible();
    expect(api.bodies(MOVE)).toEqual([{ version: 3, stage_id: "b2", confirmed: [] }]);
    // Fokus zostaje przy tej samej sprawie, choć karta jest w innej kolumnie.
    await waitFor(() => {
      expect(screen.getByRole("button", { name: `Przenieś: ${HOTEL.title}` })).toHaveFocus();
    });
  });

  it("gdy ktoś był szybszy, następna próba idzie z aktualną wersją", async () => {
    const changed = refuse(409, "case_changed", { title: "Ktoś to właśnie zmienił." });
    const api = openCases({
      [SEARCH]: [page([HOTEL]), page([{ ...HOTEL, version: 7 }]), page([moved])],
      [MOVE]: [changed, done],
    });
    await column("zapytanie");
    drag(HOTEL.title, await column("oferta"));
    const dialog = within(await screen.findByRole("dialog"));
    expect(dialog.getByRole("alert")).toHaveTextContent("Ktoś to właśnie zmienił.");
    await waitFor(() => {
      expect(api.bodies(SEARCH)).toHaveLength(2);
    });

    fireEvent.click(dialog.getByRole("button", { name: "Przenieś" }));

    await waitFor(() => {
      expect(api.bodies(MOVE)[1]).toEqual({ version: 7, stage_id: "b2", confirmed: [] });
    });
  });

  it("karta z innego procesu nie wchodzi do tej kolumny", async () => {
    const other = { ...HOTEL, id: "c5", title: "Program", line: "SOFTWARE", stage_id: "s1" };
    const api = openCases({ [SEARCH]: page([HOTEL, other as typeof HOTEL]) });
    await column("wycena");

    drag(HOTEL.title, await column("wycena"));

    expect(api.bodies(MOVE)).toEqual([]);
  });

  it("zamkniętej sprawy nie da się przenieść", async () => {
    openCases({ [SEARCH]: page([{ ...HOTEL, state: "WON" }]) });
    await column("zapytanie");

    expect(screen.queryByRole("button", { name: /Przenieś/ })).not.toBeInTheDocument();
  });
});
