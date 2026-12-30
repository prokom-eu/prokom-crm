import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { done, refuse } from "@/features/auth/__tests__/fakeApi";

import { button, CARD, CLOSED, LEADER, openCase, OPENED, press } from "./openCase";
import { HOTEL, missing, MOVE, NIP } from "./openCases";

const type = (field: HTMLElement, value: string) => {
  fireEvent.change(field, { target: { value } });
};

describe("karta sprawy", () => {
  it("mówi, co teraz zrobić, dla kogo i na jakim etapie", async () => {
    openCase();

    expect(await screen.findByRole("heading", { name: HOTEL.title, level: 1 })).toBeVisible();
    expect(screen.getByRole("heading", { name: HOTEL.next_step })).toBeVisible();
    expect(screen.getByRole("link", { name: "Pensjonat Zmyślony" })).toHaveAttribute(
      "href",
      "/klienci/k1",
    );
    expect(screen.getByText("Zasięg w pokojach na piętrze")).toBeVisible();
    const stages = within(await screen.findByRole("list", { name: "Etapy" }));
    expect(stages.getByText("zapytanie").closest("li")).toHaveAttribute("aria-current", "step");
  });

  it("zmienia następny krok z terminem według zegara firmy", async () => {
    const api = openCase({ "PUT cases/c1/next-step": done });
    const dialog = await press("Zmień następny krok");

    type(dialog.getByLabelText("Co zrobić"), "Wyślij ofertę");
    type(dialog.getByLabelText("Do kiedy"), "2099-07-08T10:00");
    fireEvent.click(dialog.getByRole("button", { name: "Zapisz" }));

    expect(await screen.findByText("Następny krok zapisany")).toBeVisible();
    expect(api.bodies("PUT cases/c1/next-step")).toEqual([
      { version: 3, next_step: { text: "Wyślij ofertę", at: "2099-07-08T08:00:00.000Z" } },
    ]);
  });

  it("zapisuje pierwszą odpowiedź i przestaje o nią pytać", async () => {
    const answered = { ...HOTEL, answered_at: "2026-12-30T09:00:00Z" };
    const api = openCase({
      [CARD]: [OPENED, { ...OPENED, row: answered }],
      "POST cases/c1/answer": done,
    });

    fireEvent.click(await button("Klient dostał odpowiedź"));

    await waitFor(() => {
      expect(
        screen.queryByRole("button", { name: "Klient dostał odpowiedź" }),
      ).not.toBeInTheDocument();
    });
    expect(api.bodies("POST cases/c1/answer")).toEqual([{}]);
  });

  it("etap zmienia się jednym kliknięciem, a odmowa mówi, czego brakuje", async () => {
    const api = openCase({ [MOVE]: missing(NIP) });

    fireEvent.click(await button("oferta"));

    expect(within(await screen.findByRole("dialog")).getByText("Dodaj NIP klienta")).toBeVisible();
    expect(screen.getByText("zapytanie").closest("li")).toHaveAttribute("aria-current", "step");
    expect(api.bodies(MOVE)).toEqual([{ version: 3, stage_id: "b2", confirmed: [] }]);
  });

  it("poprawka danych nie rusza klienta i zapisuje kwotę po polsku wpisaną", async () => {
    const api = openCase({ "PUT cases/c1": done });
    const dialog = await press("Popraw dane");

    type(dialog.getByLabelText("Wartość netto"), "5 100,50 zł");
    fireEvent.click(dialog.getByRole("button", { name: "Zapisz" }));

    expect(await screen.findByText("Dane zapisane")).toBeVisible();
    expect(api.bodies("PUT cases/c1")).toEqual([
      {
        version: 3,
        case: {
          title: HOTEL.title,
          description: "Zasięg w pokojach na piętrze",
          estimated_net: "5100.50",
          source: "PHONE",
        },
      },
    ]);
  });

  it("przekazuje sprawę osobie, która widzi tę linię", async () => {
    const api = openCase({ "PUT cases/c1/owner": done });
    const dialog = await press("Przekaż");
    fireEvent.click(await dialog.findByRole("radio", { name: "Jan Próbny" }));
    expect(dialog.queryByRole("radio", { name: "Ewa Zmyślona" })).not.toBeInTheDocument();
    fireEvent.click(dialog.getByRole("button", { name: "Przekaż" }));

    expect(await screen.findByText("Sprawa przekazana")).toBeVisible();
    expect(api.bodies("PUT cases/c1/owner")).toEqual([{ owner_id: "2" }]);
  });

  it("nie proponuje przekazania, gdy nie wolno, i mówi o ukrytym kliencie", async () => {
    const hidden = { ...OPENED, may_give: false, has_hidden_customer: true };
    openCase({ [CARD]: { ...hidden, row: { ...HOTEL, customer: null } } });

    expect(await screen.findByText("Nie widzisz tego klienta")).toBeVisible();
    expect(screen.queryByRole("button", { name: "Przekaż" })).not.toBeInTheDocument();
    const dialog = await press("Popraw dane");
    expect(dialog.queryByLabelText("Klient")).not.toBeInTheDocument();
  });

  it("sprawę do wzięcia można tylko wziąć albo opisać", async () => {
    const free = { ...HOTEL, owner_id: null, owner_name: "", next_step: "", next_step_at: null };
    const api = openCase({ [CARD]: { ...OPENED, row: free }, "POST cases/c1/take": done });

    fireEvent.click(await button(`Biorę: ${HOTEL.title}`));

    expect(await screen.findByText(/Prowadzisz tę sprawę/)).toBeVisible();
    expect(api.bodies("POST cases/c1/take")).toHaveLength(1);
    expect(screen.queryByRole("button", { name: /Wygrana|Przegrana/ })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "oferta" })).not.toBeInTheDocument();
  });

  it("bez prawa do zmian karta jest do czytania", async () => {
    openCase({}, ["cases.view"]);

    await screen.findByRole("heading", { name: HOTEL.title });
    await screen.findByRole("list", { name: "Etapy" });
    expect(screen.queryAllByRole("button")).toEqual([]);
  });

  it("sprawa cudzej linii wygląda jak zły adres", async () => {
    openCase({ [CARD]: refuse(404, "not_found") });

    expect(await screen.findByText("Nie ma tu takiego ekranu")).toBeVisible();
  });
});

describe("zamknięcie sprawy", () => {
  it("wymaga powodu z listy, a zdanie jest dobrowolne", async () => {
    const wrong = refuse(400, "invalid", { errors: { reason_id: ["To nie jest UUID."] } });
    const api = openCase({ "POST cases/c1/close": [wrong, done] });
    const dialog = await press("Przegrana, podaj powód");
    expect(dialog.queryByRole("radio", { name: "dobra opieka" })).not.toBeInTheDocument();

    fireEvent.click(dialog.getByRole("button", { name: "Zamknij sprawę" }));
    expect(await dialog.findByText("Wybierz powód.")).toBeVisible();
    fireEvent.click(dialog.getByRole("radio", { name: "za drogo" }));
    type(dialog.getByLabelText("Jedno zdanie, jeśli chcesz"), "Wybrali tańszy sprzęt");
    fireEvent.click(dialog.getByRole("button", { name: "Zamknij sprawę" }));

    expect(await screen.findByText("Sprawa zamknięta: przegrana")).toBeVisible();
    expect(api.bodies("POST cases/c1/close")[1]).toEqual({
      version: 3,
      outcome: "LOST",
      reason_id: "r2",
      why: "Wybrali tańszy sprzęt",
    });
  });

  it("zamknięta sprawa mówi, dlaczego, i da się ją otworzyć z nowym krokiem", async () => {
    const api = openCase({ [CARD]: CLOSED, "POST cases/c1/reopen": done }, LEADER);
    expect(await screen.findByText(/za drogo/)).toBeVisible();
    expect(screen.getByText("Wybrali tańszy sprzęt")).toBeVisible();
    expect(screen.queryByRole("button", { name: "Popraw dane" })).not.toBeInTheDocument();

    const dialog = await press("Otwórz ponownie");
    type(dialog.getByLabelText("Co zrobić"), "Zadzwoń");
    type(dialog.getByLabelText("Do kiedy"), "2099-01-08T10:00");
    fireEvent.click(await dialog.findByRole("radio", { name: "Jan Próbny" }));
    fireEvent.click(dialog.getByRole("button", { name: "Otwórz sprawę" }));

    expect(await screen.findByText("Sprawa jest znowu otwarta")).toBeVisible();
    expect(api.bodies("POST cases/c1/reopen")).toEqual([
      {
        version: 3,
        next_step: { text: "Zadzwoń", at: "2099-01-08T09:00:00.000Z" },
        owner_id: "2",
      },
    ]);
  });
});
