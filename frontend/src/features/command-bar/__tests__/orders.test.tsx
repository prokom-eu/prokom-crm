import { act, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { done } from "@/features/auth/__tests__/fakeApi";
import { day } from "@/features/today/__tests__/openToday";

import { bar, hits, later, openBar, PARSE, press, SEARCH, type, understood } from "./openBar";
import {
  ADD,
  ADDED,
  added,
  dialog,
  onWorkingDay,
  order,
  OWNERS,
  REMINDER,
  reminding,
  sent,
  SENTENCE,
  shown,
} from "./orderSample";

vi.mock("next/navigation", () => ({
  usePathname: () => "/",
  useRouter: () => ({ push: vi.fn() }),
}));
onWorkingDay();

describe("czynność ze zdania", () => {
  it("jest pierwsza, mówi, co powstanie, a Enter ją zapisuje", async () => {
    const api = await openBar({ ...reminding(), [ADD]: added });

    type(SENTENCE);
    expect(await shown()).toHaveTextContent(
      /Przypomnij: Maria Zmyślona.*jutro\s09:00, Karczma Watra/,
    );
    expect(order()).toHaveAttribute("aria-selected", "true");
    expect(api.bodies(ADD)).toEqual([]);
    press("Enter");

    expect(await screen.findByText(ADDED)).toBeVisible();
    expect(api.bodies(ADD)).toEqual([sent]);
    expect(api.keys(ADD)[0]).toBeTruthy();
  });

  it("da się cofnąć", async () => {
    const api = await openBar({ ...reminding(), [ADD]: added, "DELETE tasks/t1": done });
    type(SENTENCE);
    await shown();
    press("Enter");

    fireEvent.click(await screen.findByRole("button", { name: "Cofnij" }));

    expect(await screen.findByText("Zadanie cofnięte")).toBeVisible();
    expect(api.bodies("DELETE tasks/t1")).toHaveLength(1);
  });

  it("Enter przed odpowiedzią tylko ją pokazuje, a zapisuje dopiero następny", async () => {
    const slow = later(understood("reminder", REMINDER));
    const api = await openBar({ [SEARCH]: hits(), [PARSE]: slow.answer, [ADD]: added });
    type(SENTENCE);

    press("Enter");
    await slow.arrive();
    await shown();
    expect(api.bodies(ADD)).toEqual([]);
    press("Enter");

    await waitFor(() => {
      expect(api.bodies(ADD)).toHaveLength(1);
    });
  });

  it("propozycja z poprzedniego tekstu znika, gdy ktoś pisze dalej", async () => {
    await openBar({
      [SEARCH]: hits(),
      [PARSE]: [understood("reminder", REMINDER), () => new Promise<Response>(() => undefined)],
    });
    type(SENTENCE);
    await shown();

    type(`${SENTENCE}:30`);

    expect(screen.queryByRole("group", { name: "Zrób" })).not.toBeInTheDocument();
  });

  it.each([
    [{ needs: ["at"], at: null }, "bez terminu"],
    [{ warning: "past" }, "ten termin już minął"],
    [{ warning: "unsure" }, "sprawdź, czy o to chodzi"],
  ])("gdy czegoś brakuje albo coś jest niepewne, otwiera okno: %#", async (more, said) => {
    const api = await openBar({ ...reminding(more), ...OWNERS });
    type(SENTENCE);
    expect(await shown()).toHaveTextContent(said);

    press("Enter");

    const opened = within(await dialog());
    expect(opened.getByLabelText("Co zrobić")).toHaveValue("Skontaktować się: Maria Zmyślona");
    expect(opened.getByText("Karczma Watra")).toBeVisible();
    expect(api.bodies(ADD)).toEqual([]);
  });

  it.each([
    ["tuż po pojawieniu się propozycji", {}, 0],
    ["przytrzymany", { repeat: true }, 350],
  ])("Enter %s niczego nie zapisuje", async (_when, how, after) => {
    const api = await openBar({ ...reminding(), [ADD]: added });
    type(SENTENCE);
    await screen.findByRole("group", { name: "Zrób" });
    await act(() => vi.advanceTimersByTimeAsync(after));

    fireEvent.keyDown(bar(), { key: "Enter", ...how });

    await act(() => vi.advanceTimersByTimeAsync(500));
    expect(api.bodies(ADD)).toEqual([]);
  });

  it("dotknięcie propozycji, która dopiero wskoczyła na listę, niczego nie zapisuje", async () => {
    const api = await openBar({ ...reminding(), [ADD]: added });
    type(SENTENCE);
    await screen.findByRole("group", { name: "Zrób" });

    fireEvent.click(order());
    expect(api.bodies(ADD)).toEqual([]);
    fireEvent.click(await shown());

    expect(await screen.findByText(ADDED)).toBeVisible();
    expect(api.bodies(ADD)).toHaveLength(1);
  });

  it("„Cofnij” nie czeka, aż odświeżą się listy", async () => {
    await openBar({
      ...reminding(),
      [ADD]: added,
      "GET today": [day([]), () => new Promise<Response>(() => undefined)],
    });
    type(SENTENCE);
    await shown();

    press("Enter");

    expect(await screen.findByRole("button", { name: "Cofnij" })).toBeVisible();
  });
});

it("niejasnej osoby okno nie zgaduje", async () => {
  await openBar({ ...reminding({ needs: ["assignee"] }), ...OWNERS });
  type(SENTENCE);
  expect(await shown()).toHaveTextContent("wybierz osobę");

  press("Enter");
  await dialog();

  expect(await screen.findByRole("radio", { name: "Anna Testowa" })).not.toBeChecked();
});
