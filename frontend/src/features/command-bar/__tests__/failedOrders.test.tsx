import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { refuse } from "@/features/auth/__tests__/fakeApi";

import { bar, focusBar, later, openBar } from "./openBar";
import {
  ADD,
  added,
  dialog,
  giveOrder,
  onWorkingDay,
  OWNERS,
  reminding,
  sent,
  SENTENCE,
  submit,
} from "./orderSample";

vi.mock("next/navigation", () => ({
  usePathname: () => "/",
  useRouter: () => ({ push: vi.fn() }),
}));
onWorkingDay();

describe("gdy zapis się nie uda", () => {
  const lost = () => Promise.reject(new TypeError("offline"));

  it("ponowienie bez zmian ma ten sam klucz i tę samą treść", async () => {
    const api = await openBar({ ...reminding(), ...OWNERS, [ADD]: [lost, added] });
    await giveOrder();
    expect(within(await dialog()).getByText(/^Nie wiadomo, czy/)).toHaveFocus();

    submit();

    await screen.findByText("Zadanie dodane");
    expect(api.bodies(ADD)).toEqual([sent, sent]);
    expect(new Set(api.keys(ADD)).size).toBe(1);
    expect(bar()).toHaveValue("");
  });

  it("poprawione zadanie to nowa czynność", async () => {
    const api = await openBar({ ...reminding(), ...OWNERS, [ADD]: [lost, added] });
    await giveOrder();
    await dialog();

    fireEvent.change(screen.getByLabelText("Co zrobić"), { target: { value: "Oddzwonić" } });
    fireEvent.click(screen.getByRole("button", { name: "Bez klienta" }));
    submit();

    await screen.findByText("Zadanie dodane");
    expect(api.bodies(ADD)[1]).toEqual({ about: null, task: { ...sent.task, title: "Oddzwonić" } });
    expect(new Set(api.keys(ADD)).size).toBe(2);
  });

  it("zamknięcie okna oddaje zdanie do paska", async () => {
    await openBar({ ...reminding(), ...OWNERS, [ADD]: refuse(400, "deadline") });
    await giveOrder();
    await dialog();

    fireEvent.click(screen.getByRole("button", { name: "Zamknij" }));

    await waitFor(() => {
      expect(bar()).toHaveValue(SENTENCE);
    });
  });

  it("dwa nieudane zapisy to dwa okna, jedno po drugim", async () => {
    const slow = later({});
    const api = await openBar({
      ...reminding(),
      ...OWNERS,
      [ADD]: [() => slow.answer().then(lost), lost, added],
    });
    await giveOrder();
    focusBar();
    await giveOrder(`${SENTENCE}:30`);
    await dialog();
    await slow.arrive();

    submit();
    await screen.findByText("Zadanie dodane");

    expect(await dialog()).toBeVisible();
    expect(api.keys(ADD)[2]).toBe(api.keys(ADD)[1]);
  });
});
