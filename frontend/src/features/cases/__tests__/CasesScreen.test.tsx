import { act, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { done, refuse } from "@/features/auth/__tests__/fakeApi";

import { goTo } from "./address";
import {
  button,
  column,
  drag,
  dragText,
  fill,
  FREE,
  HOTEL,
  idle,
  openCases,
  page,
  SEARCH,
} from "./openCases";

vi.mock("next/navigation", () => import("./address"));
const pick = (name: string) => {
  fireEvent.click(screen.getByRole("radio", { name }));
};
beforeEach(() => {
  goTo("/sprawy");
});

describe("sprawy", () => {
  it("tablica pokazuje klienta, opiekuna, kwotę i następny krok w kolumnie etapu", async () => {
    openCases({ [SEARCH]: page([HOTEL]) });

    const cards = within(await column("zapytanie"));
    expect(cards.getByText("Pensjonat Zmyślony")).toBeVisible();
    expect(cards.getByText("Zasięg w nowym skrzydle")).toBeVisible();
    expect(cards.getByText("Wyślij pytania o zakres")).toBeVisible();
    expect(cards.getByText("Paulina Próbna")).toBeInTheDocument();
    expect(cards.getByText(/4\s200,50/)).toBeVisible();
  });

  it("lista ma te same sprawy co tablica i nie pyta serwera drugi raz", async () => {
    const api = openCases({ [SEARCH]: page([HOTEL, FREE]) });
    await column("zapytanie");

    pick("Lista");

    const table = within(screen.getByRole("table", { name: "Sprawy" }));
    expect(table.getByText("Zasięg w nowym skrzydle")).toBeVisible();
    expect(table.getByText("Kasa do budki z goframi")).toBeVisible();
    expect(api.bodies(SEARCH)).toEqual([{}]);
    expect(window.location.search).toBe("?widok=list");
  });

  it("filtry z adresu działają od razu", async () => {
    goTo("/sprawy?linia=BIZNES&czyje=MINE&widok=list");
    const api = openCases({ [SEARCH]: page([HOTEL]) });

    expect(await screen.findByRole("table")).toBeVisible();
    expect(api.bodies(SEARCH)).toEqual([{ line: "BIZNES", owner_id: "1" }]);
  });

  it("„Sprawy” w menu czyszczą filtry, bo zmienia się adres", async () => {
    goTo("/sprawy?stan=WON");
    openCases({ [SEARCH]: page([HOTEL]) });
    await column("zapytanie");

    act(() => {
      goTo("/sprawy");
    });

    expect(screen.getByRole("radio", { name: "Otwarte" })).toBeChecked();
  });

  it("na telefonie filtry otwiera przycisk, który mówi, ile ich działa", async () => {
    goTo("/sprawy?linia=BIZNES&czyje=MINE");
    openCases({ [SEARCH]: page([HOTEL]) });

    const toggle = await button("Filtry (2)");
    expect(toggle).toHaveAttribute("aria-expanded", "false");
    fireEvent.click(toggle);
    expect(toggle).toHaveAttribute("aria-expanded", "true");
  });

  it("tekst szukania nie trafia do adresu", async () => {
    const api = openCases({ [SEARCH]: page([]) });
    await screen.findByText("Nie ma otwartych spraw");

    fill("Numer albo temat", "kamery");

    expect(await screen.findByText(/Nie ma sprawy „kamery”/)).toBeVisible();
    expect(api.bodies(SEARCH)).toEqual([{}, { text: "kamery" }]);
    expect(window.location.search).toBe("");
  });

  it("dokłada starsze sprawy, a kolumna mówi, że to nie wszystkie", async () => {
    const api = openCases({ [SEARCH]: [page([HOTEL], true), page([FREE])] });
    expect(await screen.findByText(/To nie są wszystkie sprawy/)).toBeVisible();

    fireEvent.click(await button("Pokaż starsze"));

    expect(await screen.findByText("Kasa do budki z goframi")).toBeVisible();
    expect(api.bodies(SEARCH)[1]).toEqual({ after: "c1" });
    expect(screen.queryByText(/To nie są wszystkie sprawy/)).not.toBeInTheDocument();
  });

  it("„Biorę” bierze sprawę, a drugi dowiaduje się, kto był pierwszy", async () => {
    const taken = refuse(409, "case_taken", { title: "Ktoś już wziął tę sprawę.", owner: "Jan" });
    const api = openCases({ [SEARCH]: page([FREE]), "POST cases/c2/take": [taken, done] });

    fireEvent.click(await button("Biorę: Kasa do budki z goframi"));
    expect(await screen.findByText("Ktoś już wziął tę sprawę. Prowadzi: Jan")).toBeVisible();

    fireEvent.click(await button("Biorę: Kasa do budki z goframi"));
    expect(await screen.findByText(/Prowadzisz tę sprawę/)).toBeVisible();
    await waitFor(() => {
      expect(api.bodies(SEARCH)).toHaveLength(3);
    });
  });

  it("bez prawa do zmian sprawy są tylko do czytania", async () => {
    const api = openCases({ [SEARCH]: page([HOTEL, FREE]) }, ["cases.view"]);
    await screen.findByText("Kasa do budki z goframi");

    expect(screen.queryByRole("button", { name: /Biorę|Przenieś|Nowa/ })).not.toBeInTheDocument();
    drag(HOTEL.title, await column("oferta"));
    dragText(HOTEL.title, await column("oferta"));
    await idle();
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(api.bodies("PUT cases/c1/stage")).toEqual([]);
  });

  it.each([SEARCH, "GET cases/choices"])("odmowa %s wygląda jak zły adres", async (call) => {
    openCases({ [SEARCH]: page([]), [call]: refuse(403, "access_denied") });

    expect(await screen.findByText("Nie ma tu takiego ekranu")).toBeVisible();
  });

  it("kłopot z wczytaniem daje się powtórzyć", async () => {
    openCases({ [SEARCH]: [refuse(400, "error"), page([HOTEL])] });

    fireEvent.click(await button("Wczytaj jeszcze raz"));

    expect(await column("zapytanie")).toBeVisible();
  });
});
