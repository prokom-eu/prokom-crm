import { fireEvent, screen, waitFor } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { refuse } from "@/features/auth/__tests__/fakeApi";
import { ME } from "@/features/shell/__tests__/openShell";

import { CustomersScreen } from "../components/CustomersScreen";
import { button, fill, open, PAIR, ROW } from "./openCustomers";

const SEARCH = "POST customers/search";
const page = (rows: object[], has_more = false) => ({ rows, has_more });

describe("lista klientów", () => {
  it("pokazuje klienta z miastem, linią i opiekunem", async () => {
    open(<CustomersScreen />, { [SEARCH]: page([ROW]) });

    const link = await screen.findByRole("link", { name: /Hotel Zmyślony/ });
    expect(link).toHaveAttribute("href", "/klienci/k1");
    expect(link).toHaveTextContent("Rabka-Zdrój");
    expect(screen.getByRole("row", { name: /Firma Biznes Paulina Próbna/ })).toBeVisible();
    expect(screen.queryByText("Podwójne karty")).not.toBeInTheDocument();
  });

  it("filtr „Moi klienci” pyta o konto osoby, a rodzaj o rodzaj", async () => {
    const api = open(<CustomersScreen />, { [SEARCH]: page([]) });
    await screen.findByText("Nie ma jeszcze klientów");

    fireEvent.click(screen.getByRole("radio", { name: "Moi klienci" }));
    await screen.findByText("W tym widoku nikogo nie ma.");
    fireEvent.click(screen.getByRole("radio", { name: "Instytucje" }));

    await waitFor(() => {
      expect(api.bodies(SEARCH)).toEqual([{}, { owner_id: ME.id }, { kind: "INSTITUTION" }]);
    });
  });

  it("następna strona zaczyna się po ostatnim kliencie", async () => {
    const api = open(<CustomersScreen />, {
      [SEARCH]: [page([ROW], true), page([{ ...ROW, id: "k2", name: "Karczma Próbna" }])],
    });

    fireEvent.click(await button("Pokaż następnych"));

    expect(await screen.findByRole("link", { name: /Karczma/ })).toBeVisible();
    expect(api.bodies(SEARCH)[1]).toEqual({ after: { id: "k1", name: "Hotel Zmyślony" } });
  });

  it("mówi, czego nie znalazła", async () => {
    open(<CustomersScreen />, { [SEARCH]: page([]) });
    await screen.findByText("Nie ma jeszcze klientów");

    fill("Nazwa, NIP, telefon albo e-mail", "xyz");

    expect(await screen.findByText(/Nie ma klienta „xyz”/)).toBeVisible();
  });

  it("podwójne karty prowadzą do porównania", async () => {
    open(<CustomersScreen />, {
      [SEARCH]: page([ROW]),
      "GET customers/duplicates": { pairs: [PAIR] },
    });

    expect(await screen.findByRole("link", { name: "Sprawdź karty" })).toHaveAttribute(
      "href",
      "/klienci/podwojne",
    );
  });

  it("bez prawa do zmian nie ma dodawania ani podwójnych kart", async () => {
    const api = open(<CustomersScreen />, { [SEARCH]: page([]) }, ["customers.view"]);

    expect(await screen.findByText(/Gdy ktoś z Twojej linii/)).toBeVisible();
    expect(screen.queryByRole("link", { name: "Nowy klient" })).not.toBeInTheDocument();
    expect(api.keys("GET customers/duplicates")).toEqual([]);
  });

  it("odmowa wygląda jak brak ekranu, a kłopot daje się powtórzyć", async () => {
    open(<CustomersScreen />, { [SEARCH]: [refuse(400, "error"), page([ROW])] });

    fireEvent.click(await button("Wczytaj jeszcze raz"));

    expect(await screen.findByRole("link", { name: /Hotel/ })).toBeVisible();
  });
});
