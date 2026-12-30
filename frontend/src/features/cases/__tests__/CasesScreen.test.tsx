import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { done, refuse } from "@/features/auth/__tests__/fakeApi";

import { button, column, fill, FREE, HOTEL, openCases, page, press, SEARCH } from "./openCases";

vi.mock("next/navigation", () => ({
  useSearchParams: () => new URLSearchParams(window.location.search),
}));
const pick = (name: string) => {
  fireEvent.click(screen.getByRole("radio", { name }));
};
beforeEach(() => {
  window.history.replaceState(null, "", "/sprawy");
});

describe("sprawy", () => {
  it("tablica pokazuje klienta, opiekuna, kwotę i następny krok w kolumnie etapu", async () => {
    openCases({ [SEARCH]: page([HOTEL]) });

    const cards = within(await column("zapytanie"));
    expect(cards.getByText("Pensjonat Zmyślony")).toBeVisible();
    expect(cards.getByText("Wi-Fi dla 14 pokoi")).toBeVisible();
    expect(cards.getByText("Zadzwoń do pani Anny")).toBeVisible();
    expect(cards.getByText("Paulina Próbna")).toBeInTheDocument();
    expect(cards.getByText(/4\s200,50/)).toBeVisible();
  });

  it("lista ma te same sprawy co tablica i nie pyta serwera drugi raz", async () => {
    const api = openCases({ [SEARCH]: page([HOTEL, FREE]) });
    await column("zapytanie");

    pick("Lista");

    const table = within(screen.getByRole("table", { name: "Sprawy" }));
    expect(table.getByText("Wi-Fi dla 14 pokoi")).toBeVisible();
    expect(table.getByText("Druga kasa na sezon")).toBeVisible();
    expect(api.bodies(SEARCH)).toEqual([{}]);
    expect(window.location.search).toBe("?widok=list");
  });

  it("filtry z adresu działają od razu", async () => {
    window.history.replaceState(null, "", "/sprawy?linia=BIZNES&czyje=MINE&widok=list");
    const api = openCases({ [SEARCH]: page([HOTEL]) });

    expect(await screen.findByRole("table")).toBeVisible();
    expect(api.bodies(SEARCH)).toEqual([{ line: "BIZNES", owner_id: "1" }]);
  });

  it("na telefonie filtry otwiera przycisk, który mówi, ile ich działa", async () => {
    window.history.replaceState(null, "", "/sprawy?linia=BIZNES&czyje=MINE");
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

    expect(await screen.findByText("Druga kasa na sezon")).toBeVisible();
    expect(api.bodies(SEARCH)[1]).toEqual({ after: "c1" });
    expect(screen.queryByText(/To nie są wszystkie sprawy/)).not.toBeInTheDocument();
  });

  it("„Biorę” bierze sprawę, a drugi dowiaduje się, kto był pierwszy", async () => {
    const taken = refuse(409, "case_taken", { title: "Ktoś już wziął tę sprawę.", owner: "Jan" });
    const api = openCases({ [SEARCH]: page([FREE]), "POST cases/c2/take": [taken, done] });

    fireEvent.click(await button("Biorę: Druga kasa na sezon"));
    expect(await screen.findByText("Ktoś już wziął tę sprawę. Prowadzi: Jan")).toBeVisible();

    fireEvent.click(await button("Biorę: Druga kasa na sezon"));
    expect(await screen.findByText(/Prowadzisz tę sprawę/)).toBeVisible();
    await waitFor(() => {
      expect(api.bodies(SEARCH)).toHaveLength(3);
    });
  });

  it("dodaje sprawę z klientem znalezionym po nazwie", async () => {
    const api = openCases({
      [SEARCH]: page([]),
      "POST cases": { id: "c9" },
      "POST customers/search": { rows: [{ id: "k1", name: "Hotel", city: "" }], has_more: false },
    });
    const dialog = await press("Nowa sprawa");
    fireEvent.change(dialog.getByLabelText("O co chodzi"), { target: { value: "Kamery" } });
    fireEvent.click(dialog.getByRole("radio", { name: "Biznes" }));
    fireEvent.change(dialog.getByLabelText("Klient"), { target: { value: "hot" } });
    fireEvent.click(await dialog.findByRole("button", { name: "Hotel" }));

    fireEvent.click(dialog.getByRole("button", { name: "Dodaj sprawę" }));

    expect(await screen.findByText(/Sprawa dodana/)).toBeVisible();
    expect(api.bodies("POST cases")).toEqual([
      {
        line: "BIZNES",
        kind: "SALE",
        case: { title: "Kamery", description: "", customer_id: "k1", source: "UNKNOWN" },
      },
    ]);
    expect(api.keys("POST cases")[0]).toBeTruthy();
  });

  it("bez prawa do zmian sprawy są tylko do czytania", async () => {
    openCases({ [SEARCH]: page([HOTEL, FREE]) }, ["cases.view"]);
    await screen.findByText("Druga kasa na sezon");

    expect(screen.queryByRole("button", { name: /Biorę|Przenieś|Nowa/ })).not.toBeInTheDocument();
    expect(screen.getByText("Druga kasa na sezon").closest("li")).not.toHaveAttribute(
      "draggable",
      "true",
    );
  });

  it("odmowa wygląda jak brak ekranu, a kłopot daje się powtórzyć", async () => {
    openCases({ [SEARCH]: [refuse(400, "error"), page([HOTEL])] });

    fireEvent.click(await button("Wczytaj jeszcze raz"));

    expect(await column("zapytanie")).toBeVisible();
  });
});
