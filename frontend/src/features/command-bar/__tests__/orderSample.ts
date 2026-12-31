import { act, fireEvent, screen, within } from "@testing-library/react";
import { afterEach, beforeEach, vi } from "vitest";

import { hits, PARSE, press, SEARCH, type, understood, WATRA } from "./openBar";

/** Czwartek, 14 stycznia 2027, 10:00 w Warszawie. */
export function onWorkingDay() {
  beforeEach(() => {
    vi.useFakeTimers({ shouldAdvanceTime: true, now: new Date("2027-01-14T09:00:00Z") });
  });
  afterEach(() => {
    vi.useRealTimers();
  });
}

export const ADD = "POST tasks";
export const SENTENCE = "przypomnij Maria jutro o 9";
export const TOMORROW = "2027-01-15T08:00:00Z";
export const REMINDER = { customer: WATRA, person: "Maria Zmyślona", at: TOMORROW };
export const reminding = (more: object = {}) => ({
  [SEARCH]: hits(),
  [PARSE]: understood("reminder", { ...REMINDER, ...more }),
});
export const added = () => Response.json({ id: "t1" }, { status: 201 });
export const order = () => within(screen.getByRole("group", { name: "Zrób" })).getByRole("option");
/** Propozycja na ekranie na tyle długo, że dało się ją przeczytać. */
export const shown = async () => {
  await screen.findByRole("group", { name: "Zrób" });
  await act(() => vi.advanceTimersByTimeAsync(350));
  return order();
};
export const ADDED = /^Dodane: Skontaktować się: Maria Zmyślona, jutro/;
export const sent = {
  about: { customer_id: "k1" },
  task: { title: "Skontaktować się: Maria Zmyślona", assignee_id: "1", due_at: TOMORROW },
};
export const dialog = () => screen.findByRole("dialog", { name: "Nowe zadanie" });
export const submit = () => {
  fireEvent.click(screen.getByRole("button", { name: "Dodaj" }));
};
export const OWNERS = { "GET cases/owners": { owners: [{ id: "1", name: "Anna Testowa" }] } };
/** Wpisuje zdanie, czeka na propozycję i zatwierdza ją. */
export async function giveOrder(sentence = SENTENCE) {
  type(sentence);
  await shown();
  press("Enter");
}
