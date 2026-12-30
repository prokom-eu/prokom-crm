import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { done, refuse } from "@/features/auth/__tests__/fakeApi";

import { CustomerScreen } from "../components/CustomerScreen";
import { ANNA, button, fill, HOTEL, open, press } from "./openCustomers";

const CARD = "GET customers/k1";
const HISTORY = "GET customers/k1/timeline";
const happened = (id: string, type: string, details = {}) => ({
  id,
  type,
  details,
  occurred_at: "2026-12-29T07:00:00Z",
  actor_name: "",
});
const answers = {
  [CARD]: HOTEL,
  [HISTORY]: { events: [happened("e1", "customer.created")], has_more: false },
};
const openCard = (more = {}, permissions?: string[]) =>
  open(<CustomerScreen id="k1" />, { ...answers, ...more }, permissions);
const on = { customer_id: "k1", version: 4 };

describe("karta klienta", () => {
  it("telefon i e-mail otwierają się jednym dotknięciem", async () => {
    openCard();

    const call = await screen.findByRole("link", { name: "Zadzwoń: Anna Zmyślona" });
    expect(call).toHaveAttribute("href", "tel:+48600000000");
    expect(screen.getByRole("link", { name: /^600.000.000$/ })).toHaveAttribute(
      "href",
      "tel:+48600000000",
    );
    expect(screen.getByRole("link", { name: "anna@example.test" })).toHaveAttribute(
      "href",
      "mailto:anna@example.test",
    );
  });

  it("historia mówi po polsku, które pola się zmieniły, i doczytuje starsze", async () => {
    const changed = happened("e2", "customer.changed", {
      data: { fields: ["name", "zupełnie_nowe"] },
    });
    openCard({
      [HISTORY]: [
        { events: [changed], has_more: true },
        { events: [happened("e1", "customer.czegos_nie_znam")], has_more: false },
      ],
    });

    expect(await screen.findByText("Zmieniono: nazwa")).toBeVisible();
    fireEvent.click(await button("Pokaż starsze"));
    expect(await screen.findByText("Inna zmiana")).toBeVisible();
  });

  it("poprawka nazwy zostawia płatnika, polecającego i źródło z importu", async () => {
    const api = openCard({ "PUT customers/k1": done });
    const dialog = await press("Popraw dane");

    fill("Nazwa", "Hotel Nowy");
    fireEvent.click(dialog.getByRole("button", { name: "Zapisz" }));

    await waitFor(() => {
      expect(api.bodies("PUT customers/k1")).toMatchObject([
        {
          version: 4,
          card: { name: "Hotel Nowy", source: "IMPORT", payer: "k9", referred_by: "k8" },
        },
      ]);
    });
  });

  it("adres poprawia się i usuwa z wersją karty", async () => {
    const api = openCard({
      "PUT customers/addresses/a1": done,
      "POST customers/addresses/a1/remove": done,
    });
    const change = await press("Popraw: Próbna 1, 34-700 Rabka-Zdrój");
    fill("Ulica i numer", "Próbna 2");
    fireEvent.click(change.getByRole("button", { name: "Zapisz" }));
    await waitFor(() => {
      expect(api.bodies("PUT customers/addresses/a1")).toMatchObject([
        { ...on, address: { street: "Próbna 2", kind: "DELIVERY" } },
      ]);
    });
    await waitFor(() => {
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    });

    const remove = await press("Usuń: Próbna 1, 34-700 Rabka-Zdrój");
    fireEvent.click(remove.getByRole("button", { name: "Usuń adres" }));

    await waitFor(() => {
      expect(api.bodies("POST customers/addresses/a1/remove")).toEqual([on]);
    });
  });

  it("głównej osoby nie da się odznaczyć przy poprawianiu", async () => {
    const api = openCard({ "PUT customers/people/o1": done });
    const dialog = await press("Popraw: Anna Zmyślona");
    expect(dialog.queryByRole("checkbox")).not.toBeInTheDocument();

    fireEvent.click(dialog.getByRole("button", { name: "Zapisz" }));

    await waitFor(() => {
      expect(api.bodies("PUT customers/people/o1")).toMatchObject([
        { ...on, person: { is_main: true, first_name: "Anna" } },
      ]);
    });
  });

  it("połączenie kart da się cofnąć", async () => {
    const UNDO = "DELETE customers/merges/m1";
    const merge = { id: "m1", source: { id: "k2", name: "Hotel bis" } };
    const api = openCard({ [CARD]: { ...HOTEL, undoable_merge: merge }, [UNDO]: done });
    const dialog = await press("Cofnij połączenie");

    fireEvent.click(dialog.getByRole("button", { name: "Rozdziel karty" }));

    await waitFor(() => {
      expect(api.keys(UNDO)).toHaveLength(1);
    });
  });

  it.each([
    ["bez prawa do zmian", {}, ["customers.view"]],
    [
      "w archiwum",
      { [CARD]: { ...HOTEL, state: "ARCHIVED", people: [{ ...ANNA, consents: [] }] } },
      undefined,
    ],
  ])("karta %s jest tylko do czytania", async (_when, more, permissions) => {
    openCard(more, permissions);

    const main = within(await screen.findByRole("main"));
    expect(await main.findByRole("heading", { name: "Hotel Zmyślony" })).toBeVisible();
    await main.findByText("Karta założona");
    expect(main.queryByRole("button")).not.toBeInTheDocument();
  });

  it("cudza karta wygląda tak samo jak nieistniejąca", async () => {
    openCard({ [CARD]: refuse(403, "record_denied") });

    await waitFor(() => {
      expect(screen.queryByText("Wróć do klientów")).not.toBeInTheDocument();
    });
    expect(screen.queryByText("Ludzie")).not.toBeInTheDocument();
  });
});
