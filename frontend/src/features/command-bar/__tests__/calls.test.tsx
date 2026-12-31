import { screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { done, refuse } from "@/features/auth/__tests__/fakeApi";

import {
  hits,
  openBar,
  PARSE,
  press,
  SEARCH,
  type,
  understood,
  WATRA,
  WITH_TASKS,
} from "./openBar";
import { ADD, added, onWorkingDay, shown, TOMORROW } from "./orderSample";

const push = vi.fn();
vi.mock("next/navigation", () => ({
  usePathname: () => "/",
  useRouter: () => ({ push }),
}));
onWorkingDay();

describe("telefon ze zdania", () => {
  const CALL = { customer: WATRA, person: "Zenon Zmyślony", number: "+48600000001" };
  const assign = vi.fn();
  beforeEach(() => {
    push.mockClear();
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

    await waitFor(() => {
      expect(assign).toHaveBeenCalledWith("tel:+48600000001");
    });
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

  it("nieudany ślad nie jest cichy", async () => {
    await openBar({
      [SEARCH]: hits(),
      [PARSE]: understood("call", CALL),
      "POST customers/k1/calls": refuse(500, "error"),
    });
    type("zadzwoń do Zenona");
    await shown();

    press("Enter");

    expect(await screen.findByText(/^Nie udało się zapisać telefonu/)).toBeVisible();
  });

  it("„zadzwoń jutro o 9” to przypomnienie, a nie telefon teraz", async () => {
    const api = await openBar(
      {
        [SEARCH]: hits(),
        [PARSE]: understood("call", { ...CALL, at: TOMORROW }),
        [ADD]: added,
        "GET menu": WITH_TASKS,
      },
      ["tasks.edit"],
    );
    type("zadzwoń do Zenona jutro o 9");
    expect(await shown()).toHaveTextContent("Przypomnij: Zadzwonić: Zenon Zmyślony");

    press("Enter");

    await waitFor(() => {
      expect(api.bodies(ADD)).toHaveLength(1);
    });
    expect(assign).not.toHaveBeenCalled();
  });

  it("przy wyłączonych Zadaniach „zadzwoń jutro” otwiera kartę klienta", async () => {
    await openBar({ [SEARCH]: hits(), [PARSE]: understood("call", { ...CALL, at: TOMORROW }) }, [
      "tasks.edit",
    ]);
    type("zadzwoń do Zenona jutro o 9");
    await shown();

    press("Enter");

    expect(push).toHaveBeenCalledWith("/klienci/k1");
    expect(assign).not.toHaveBeenCalled();
  });
});
