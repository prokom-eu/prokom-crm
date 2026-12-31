import { act, fireEvent, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { refuse } from "@/features/auth/__tests__/fakeApi";
import { goOffline } from "@/features/capture/__tests__/openCapture";

import {
  bar,
  CAMERAS,
  focusBar,
  hit,
  hits,
  HOTEL,
  later,
  names,
  openBar,
  press,
  SEARCH,
  type,
} from "./openBar";

const push = vi.fn();
vi.mock("next/navigation", () => ({
  usePathname: () => "/",
  useRouter: () => ({ push }),
}));
beforeEach(() => {
  push.mockClear();
});
const chosen = () => screen.getByRole("option", { selected: true });
const newCase = () => screen.findByRole("dialog");

describe("Enter przed odpowiedzią", () => {
  it("bez zasięgu od razu otwiera zapis nowej sprawy", async () => {
    await openBar({ [SEARCH]: () => Promise.reject(new TypeError("offline")) });
    const comeBack = goOffline();

    type("Hotel chce kamery");
    press("Enter");

    expect(await newCase()).toBeVisible();
    comeBack();
  });

  it("nie czeka na ponowienia, gdy serwer ma awarię", async () => {
    await openBar({ [SEARCH]: refuse(500, "error") });

    type("Hotel chce kamery");
    press("Enter");

    expect(await newCase()).toBeVisible();
  });

  it("dwa razy otwiera raz", async () => {
    const slow = later(hits(HOTEL));
    await openBar({ [SEARCH]: slow.answer });
    type("hotel");

    press("Enter");
    press("Enter");
    await slow.arrive();

    await waitFor(() => {
      expect(push).toHaveBeenCalledTimes(1);
    });
  });

  it.each([
    ["zmiana tekstu", () => type("hotele")],
    ["Escape", () => press("Escape")],
    ["filtr", () => fireEvent.click(screen.getByRole("button", { name: "Sprawy" }))],
  ])("%s go unieważnia", async (_what, change) => {
    const slow = later(hits(HOTEL));
    await openBar({ [SEARCH]: slow.answer });
    type("hotel");
    press("Enter");

    change();
    await slow.arrive();

    expect(push).not.toHaveBeenCalled();
  });

  it("ekran, który pasuje tylko środkiem nazwy, nie wyprzedza klienta", async () => {
    await openBar({ [SEARCH]: hits(hit("customer", "k9", "Kontorex")) });

    type("onto");
    press("Enter");

    await waitFor(() => {
      expect(push).toHaveBeenCalledWith("/klienci/k9");
    });
  });
});

describe("wyniki, które przyszły później", () => {
  it("nie zabierają pozycji wybranej strzałką", async () => {
    const slow = later(hits(HOTEL));
    await openBar({ [SEARCH]: slow.answer });
    type("ofe");
    press("ArrowDown");
    expect(chosen()).toHaveTextContent("Nowa sprawa: ofe");

    await slow.arrive();
    await screen.findByText(HOTEL.title);

    expect(chosen()).toHaveTextContent("Nowa sprawa: ofe");
  });

  it("nie podmieniają ekranu, którego nazwę ktoś pisze", async () => {
    await openBar({ [SEARCH]: hits(hit("case", "c2", "Oferty dla szkoły")) });
    type("ofe");
    await screen.findByText("Oferty dla szkoły");

    press("Enter");

    expect(push).toHaveBeenCalledWith("/oferty");
  });

  it("nie pokazują się przy zupełnie innym tekście", async () => {
    await openBar({ [SEARCH]: [hits(HOTEL), () => new Promise<Response>(() => undefined)] });
    type("hotel");
    await screen.findByText(HOTEL.title);
    press("Escape");
    focusBar();

    type("jodla");

    expect(screen.queryByText(HOTEL.title)).not.toBeInTheDocument();
    expect(names()).toEqual([expect.stringContaining("Nowa sprawa: jodla")]);
  });
});

it("wklejonego maila pasek nie szuka", async () => {
  const api = await openBar({ [SEARCH]: hits() });

  type("Dzień dobry ".repeat(30));
  press("Enter");

  expect(await newCase()).toBeVisible();
  expect(api.bodies(SEARCH)).toEqual([]);
});

it("Escape działa też na filtrze, a fokus wraca tam, gdzie był", async () => {
  await openBar({ [SEARCH]: hits(CAMERAS) });
  const field = screen.getByLabelText("Pole na ekranie");
  act(() => {
    field.focus();
  });
  focusBar();
  type("kamery");
  await screen.findByText(CAMERAS.title);
  const filter = screen.getByRole("button", { name: "Sprawy" });
  act(() => {
    filter.focus();
  });
  fireEvent.click(filter);
  expect(bar()).toHaveFocus();
  act(() => {
    filter.focus();
  });

  fireEvent.keyDown(filter, { key: "Escape" });

  expect(screen.queryByRole("listbox")).not.toBeInTheDocument();
  expect(field).toHaveFocus();
});
