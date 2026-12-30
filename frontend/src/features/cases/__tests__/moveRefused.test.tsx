import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { done, refuse } from "@/features/auth/__tests__/fakeApi";

import { goTo } from "./address";
import {
  ACCEPTED,
  column,
  DATE,
  drag,
  HOTEL,
  missing,
  MOVE,
  NIP,
  openCases,
  page,
  SEARCH,
} from "./openCases";

vi.mock("next/navigation", () => import("./address"));
beforeEach(() => {
  goTo("/sprawy");
});
const moved = { ...HOTEL, version: 4, stage_id: "b2" };

describe("odmowa zmiany etapu", () => {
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

  it("dwa warunki można potwierdzić po kolei: pierwszy nie przepada", async () => {
    const answers = [missing(ACCEPTED, DATE), missing(DATE), done];
    const api = openCases({ [SEARCH]: page([HOTEL]), [MOVE]: answers });
    await column("zapytanie");
    drag(HOTEL.title, await column("wdrożenie"));
    const dialog = within(await screen.findByRole("dialog"));
    const tick = async (name: string) => {
      fireEvent.click(await dialog.findByRole("checkbox", { name }));
      fireEvent.click(dialog.getByRole("button", { name: "Przenieś" }));
    };

    await tick("Klient zaakceptował ofertę");
    await waitFor(() => {
      expect(api.bodies(MOVE)).toHaveLength(2);
    });
    await waitFor(() => {
      expect(dialog.getByRole("button", { name: "Przenieś" })).not.toHaveAttribute("aria-busy");
    });
    expect(dialog.getByRole("checkbox", { name: "Klient zaakceptował ofertę" })).toBeChecked();
    await tick("Termin jest ustalony z klientem");

    await waitFor(() => {
      expect(api.bodies(MOVE)[2]).toMatchObject({
        confirmed: ["HAS_ACCEPTED_OFFER", "HAS_AGREED_DATE"],
      });
    });
  });

  it("okno z odmową zostaje, choć sprawa zniknęła z widoku", async () => {
    const changed = refuse(409, "case_changed", { title: "Ktoś to właśnie zmienił." });
    openCases({ [SEARCH]: [page([HOTEL]), page([])], [MOVE]: changed });
    await column("zapytanie");

    drag(HOTEL.title, await column("oferta"));

    const dialog = within(await screen.findByRole("dialog"));
    expect(await dialog.findByText(/nie ma już w tym widoku/)).toBeVisible();
    expect(dialog.getByText("Ktoś to właśnie zmienił.")).toBeVisible();
    expect(dialog.getByRole("button", { name: "Przenieś" })).toBeDisabled();
  });

  it("gdy ktoś przeniósł ją na ten sam etap, nie ma czego wysyłać", async () => {
    const changed = refuse(409, "case_changed", { title: "Ktoś to właśnie zmienił." });
    openCases({ [SEARCH]: [page([HOTEL]), page([moved])], [MOVE]: changed });
    await column("zapytanie");

    drag(HOTEL.title, await column("oferta"));

    const dialog = within(await screen.findByRole("dialog"));
    await waitFor(() => {
      expect(dialog.getByRole("button", { name: "Przenieś" })).toBeDisabled();
    });
  });
});
