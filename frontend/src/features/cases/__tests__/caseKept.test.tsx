import { fireEvent, screen, waitFor } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { done, refuse } from "@/features/auth/__tests__/fakeApi";

import { button, CARD, CLOSED, openCase, OPENED, press } from "./openCase";
import { HOTEL } from "./openCases";

const EDIT = "PUT cases/c1";
const type = (field: HTMLElement, value: string) => {
  fireEvent.change(field, { target: { value } });
};
const customerIn = (body: unknown) => (body as { case: object }).case;

describe("klient w poprawianiu danych", () => {
  it("„Zmień” bez wyboru z listy zostawia obecnego i mówi o tym", async () => {
    const api = openCase({ [EDIT]: done, "POST customers/search": { rows: [], has_more: false } });
    const dialog = await press("Popraw dane");

    fireEvent.click(dialog.getByRole("button", { name: "Zmień" }));
    expect(dialog.getByText(/Zostaje .*, dopóki nie wybierzesz innego/)).toBeVisible();
    type(dialog.getByLabelText("Klient"), "Karczma");
    fireEvent.click(dialog.getByRole("button", { name: "Zapisz" }));

    expect(await screen.findByText("Dane zapisane")).toBeVisible();
    expect(customerIn(api.bodies(EDIT)[0])).not.toHaveProperty("customer_id");
  });

  it("ukryty klient nie jest odpinany", async () => {
    const hidden = { ...OPENED, has_hidden_customer: true, row: { ...HOTEL, customer: null } };
    const api = openCase({ [CARD]: hidden, [EDIT]: done });
    const dialog = await press("Popraw dane");

    fireEvent.click(dialog.getByRole("button", { name: "Zapisz" }));

    expect(await screen.findByText("Dane zapisane")).toBeVisible();
    expect(customerIn(api.bodies(EDIT)[0])).not.toHaveProperty("customer_id");
  });

  it("okno nie zaczyna od przycisku, który zmienia klienta", async () => {
    openCase();
    const dialog = await press("Popraw dane");

    expect(dialog.getByRole("button", { name: "Zmień" })).not.toHaveFocus();
  });
});

describe("wpisany tekst i miejsce na ekranie", () => {
  it("zostają, gdy ktoś w tym czasie zamknął sprawę", async () => {
    const closed = refuse(409, "case_closed", { title: "Ta sprawa jest już zamknięta." });
    openCase({ [CARD]: [OPENED, CLOSED], [EDIT]: closed });
    const dialog = await press("Popraw dane");
    type(dialog.getByLabelText("Czego potrzebuje"), "Długi opis");

    fireEvent.click(dialog.getByRole("button", { name: "Zapisz" }));

    expect(await dialog.findByText("Ta sprawa jest już zamknięta.")).toBeVisible();
    expect(await screen.findByText(/Przegrana: za drogo/)).toBeInTheDocument();
    expect(dialog.getByLabelText("Czego potrzebuje")).toHaveValue("Długi opis");
  });

  it("kliknięty etap zachowuje fokus po zmianie", async () => {
    openCase({
      [CARD]: [OPENED, { ...OPENED, row: { ...HOTEL, stage_id: "b2" } }],
      "PUT cases/c1/stage": done,
    });
    const offer = await button("oferta");
    offer.focus();

    fireEvent.click(offer);

    await waitFor(() => {
      expect(screen.getByText("oferta").closest("li")).toHaveAttribute("aria-current", "step");
    });
    expect(await screen.findByText(/oferta/, { selector: "button" })).toHaveFocus();
  });

  it("po odpowiedzi fokus wraca do nagłówka, a krok zmienia się dopiero po zapisie", async () => {
    let finish: (answer: Response) => void = () => undefined;
    const waiting = () =>
      new Promise<Response>((resolve) => {
        finish = resolve;
      });
    const answered = { ...OPENED, row: { ...HOTEL, answered_at: "2026-12-30T09:00:00Z" } };
    openCase({
      [CARD]: [{ ...OPENED, row: { ...HOTEL, answered_at: null } }, answered],
      "POST cases/c1/answer": waiting,
    });
    const answer = await button("Klient dostał odpowiedź");
    answer.focus();
    fireEvent.click(answer);

    const change = await button("Zmień następny krok");
    await waitFor(() => {
      expect(change).toHaveAttribute("aria-busy", "true");
    });
    fireEvent.click(change);
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    finish(done());

    expect(await screen.findByText("Pierwsza odpowiedź zapisana")).toBeVisible();
    await waitFor(() => {
      expect(screen.getByRole("heading", { name: HOTEL.next_step })).toHaveFocus();
    });
  });
});
