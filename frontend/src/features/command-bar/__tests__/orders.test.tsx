import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { done, refuse } from "@/features/auth/__tests__/fakeApi";

import { hits, later, openBar, PARSE, press, SEARCH, type, understood, WATRA } from "./openBar";

const push = vi.fn();
vi.mock("next/navigation", () => ({
  usePathname: () => "/",
  useRouter: () => ({ push }),
}));
beforeEach(() => {
  vi.useFakeTimers({ shouldAdvanceTime: true, now: new Date("2027-01-14T09:00:00Z") });
  push.mockClear();
});
afterEach(() => {
  vi.useRealTimers();
});

const ADD = "POST tasks";
const SENTENCE = "przypomnij Maria jutro o 9";
const TOMORROW = "2027-01-15T08:00:00Z";
const REMINDER = { customer: WATRA, person: "Maria Zmyślona", at: TOMORROW };
const reminding = (more: object = {}) => ({
  [SEARCH]: hits(),
  [PARSE]: understood("reminder", { ...REMINDER, ...more }),
});
const added = () => Response.json({ id: "t1" }, { status: 201 });
const order = () => within(screen.getByRole("group", { name: "Zrób" })).getByRole("option");
const shown = async () => {
  await screen.findByRole("group", { name: "Zrób" });
  return order();
};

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

    expect(await screen.findByText("Zadanie dodane")).toBeVisible();
    expect(api.bodies(ADD)).toEqual([
      {
        about: { customer_id: "k1" },
        task: { title: "Skontaktować się: Maria Zmyślona", assignee_id: "1", due_at: TOMORROW },
      },
    ]);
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
    const api = await openBar({ ...reminding(more), "GET cases/owners": { owners: [] } });
    type(SENTENCE);
    expect(await shown()).toHaveTextContent(said);

    press("Enter");

    const dialog = await screen.findByRole("dialog", { name: "Nowe zadanie" });
    expect(within(dialog).getByLabelText("Co zrobić")).toHaveValue(
      "Skontaktować się: Maria Zmyślona",
    );
    expect(within(dialog).getByText("Karczma Watra")).toBeVisible();
    expect(api.bodies(ADD)).toEqual([]);
  });

  it("nieudany zapis nie gubi zdania", async () => {
    await openBar({
      ...reminding(),
      [ADD]: refuse(400, "deadline"),
      "GET cases/owners": { owners: [] },
    });
    type(SENTENCE);
    await shown();

    press("Enter");

    const dialog = await screen.findByRole("dialog", { name: "Nowe zadanie" });
    expect(within(dialog).getByLabelText("Do kiedy")).toHaveValue("2027-01-15T09:00");
  });
});

describe("telefon ze zdania", () => {
  const CALL = { customer: WATRA, person: "Zenon Zmyślony", number: "+48600000001" };
  const assign = vi.fn();
  beforeEach(() => {
    assign.mockClear();
    vi.stubGlobal("location", { assign, href: "http://localhost/" });
  });
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("dzwoni i zostawia ślad na karcie", async () => {
    const api = await openBar({
      [SEARCH]: hits(),
      [PARSE]: understood("call", CALL),
      "POST customers/k1/calls": done,
    });
    type("zadzwoń do Zenona");
    expect(await shown()).toHaveTextContent("Zadzwoń: Zenon ZmyślonyKarczma Watra");

    press("Enter");

    expect(assign).toHaveBeenCalledWith("tel:+48600000001");
    await waitFor(() => {
      expect(api.keys("POST customers/k1/calls")[0]).toBeTruthy();
    });
  });

  it.each([{ number: "", needs: ["number"] }, { warning: "unsure" }])(
    "bez numeru i bez pewności otwiera kartę: %#",
    async (more) => {
      await openBar({ [SEARCH]: hits(), [PARSE]: understood("call", { ...CALL, ...more }) });
      type("zadzwoń do Zenona");
      await shown();

      press("Enter");

      expect(push).toHaveBeenCalledWith("/klienci/k1");
      expect(assign).not.toHaveBeenCalled();
    },
  );
});
