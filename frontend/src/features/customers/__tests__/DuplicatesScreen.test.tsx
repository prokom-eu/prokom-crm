import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { done, refuse } from "@/features/auth/__tests__/fakeApi";

import { DuplicatesScreen } from "../components/DuplicatesScreen";
import { button, HOTEL, open, PAIR } from "./openCustomers";

const PAIRS = "GET customers/duplicates";
const MERGE = "POST customers/k2/merge";
const SECOND = { ...HOTEL, id: "k2", name: "Hotel Zmyślony bis", regon: "123456785" };
// why: podstawione odpowiedzi zużywają się po kolei, więc każdy test ma swoje.
const cards = () => ({
  [PAIRS]: [{ pairs: [PAIR] }, { pairs: [] }],
  "GET customers/k1": HOTEL,
  "GET customers/k2": SECOND,
});
const row = async (name: string) => within(await screen.findByRole("radiogroup", { name }));

describe("podwójne karty", () => {
  it("pokazuje obie karty i łączy je z wybranymi polami", async () => {
    const api = open(<DuplicatesScreen />, { ...cards(), [MERGE]: done });
    expect(await screen.findByText(/Zgadza się: ten sam NIP/)).toBeVisible();
    const name = await row("Nazwa");
    expect(name.getByRole("radio", { name: "Pierwsza karta: Hotel Zmyślony" })).toBeChecked();

    fireEvent.click(name.getByRole("radio", { name: "Druga karta: Hotel Zmyślony bis" }));
    fireEvent.click(await button("To ta sama, połącz karty"));

    expect(await screen.findByText("Nie ma podwójnych kart")).toBeVisible();
    expect(api.bodies(MERGE)).toEqual([{ target_id: "k1", taken: ["name", "regon"] }]);
  });

  it("puste pole pierwszej karty bierze z drugiej, bo tak zrobi serwer", async () => {
    open(<DuplicatesScreen />, cards());

    const regon = await row("REGON");

    expect(regon.getByRole("radio", { name: "Druga karta: 123456785" })).toBeChecked();
    expect(regon.getByRole("radio", { name: "Pierwsza karta: brak" })).toBeDisabled();
  });

  it("dwaj różni klienci znikają z listy na stałe", async () => {
    const DISMISS = "POST customers/duplicates/p1/dismiss";
    const api = open(<DuplicatesScreen />, { ...cards(), [DISMISS]: done });

    fireEvent.click(await button("To dwaj różni klienci"));

    expect(await screen.findByText("Nie ma podwójnych kart")).toBeVisible();
    expect(api.keys(DISMISS)).toHaveLength(1);
  });

  it("„później” niczego nie zapisuje i pokazuje następną parę", async () => {
    const next = { ...PAIR, id: "p2", first: PAIR.second, second: PAIR.first };
    const api = open(<DuplicatesScreen />, { ...cards(), [PAIRS]: { pairs: [PAIR, next] } });
    expect(await button("Sprawdź: Hotel Zmyślony bis")).toBeVisible();

    fireEvent.click(await button("Zdecyduję później"));
    await waitFor(() => {
      expect(screen.queryByText("W kolejce")).not.toBeInTheDocument();
    });
    fireEvent.click(await button("Zdecyduję później"));

    expect(await screen.findByText("Reszta czeka na później")).toBeVisible();
    fireEvent.click(await button("Pokaż od początku"));
    expect(await button("To ta sama, połącz karty")).toBeVisible();
    expect(api.sent.every(({ call }) => call.startsWith("GET"))).toBe(true);
  });

  it("NIP, który ktoś właśnie wpisał, nie zostaje zastąpiony", async () => {
    const without = { ...HOTEL, nip: "" };
    const api = open(<DuplicatesScreen />, {
      ...cards(),
      "GET customers/k1": [without, HOTEL],
      [PAIRS]: [{ pairs: [PAIR] }, { pairs: [PAIR] }, { pairs: [] }],
      [MERGE]: [refuse(409, "customer_not_active", { title: "Karta jest w archiwum." }), done],
    });
    expect((await row("NIP")).getByRole("radio", { name: /^Druga/ })).toBeChecked();

    fireEvent.click(await button("To ta sama, połącz karty"));
    expect(await screen.findByText("Karta jest w archiwum.", { selector: "main *" })).toBeVisible();
    await waitFor(() => {
      expect(
        screen.getAllByRole("radio", { name: /^Pierwsza karta: 1234563218/ })[0],
      ).toBeChecked();
    });
    fireEvent.click(await button("To ta sama, połącz karty"));

    await waitFor(() => {
      expect(api.bodies(MERGE)).toMatchObject([{ taken: ["nip", "regon"] }, { taken: ["regon"] }]);
    });
  });

  it("nieznane źródło ustępuje znanemu, a płatnika widać przed decyzją", async () => {
    open(<DuplicatesScreen />, {
      ...cards(),
      "GET customers/k1": { ...HOTEL, source: "UNKNOWN" },
      "GET customers/k2": { ...SECOND, source: "REFERRAL" },
    });

    const source = await row("Skąd o nas wie");

    expect(source.getByRole("radio", { name: "Druga karta: Polecenie" })).toBeChecked();
    expect(screen.getAllByText("Spółka Płacąca")).toHaveLength(2);
    expect(screen.getAllByText("anna@example.test")).toHaveLength(2);
  });
});
