import { act, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { refuse } from "@/features/auth/__tests__/fakeApi";

import {
  bar,
  CAMERAS,
  hit,
  hits,
  HOTEL,
  names,
  NOTE,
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

const settled = () => act(() => vi.advanceTimersByTimeAsync(150));

beforeEach(() => {
  vi.useFakeTimers({ shouldAdvanceTime: true });
  push.mockClear();
});
afterEach(() => {
  vi.useRealTimers();
});

describe("szukanie w pasku", () => {
  it("pokazuje klientów, sprawy i szkice, a na końcu zapis nowej sprawy", async () => {
    await openBar({ [SEARCH]: hits(NOTE, CAMERAS, HOTEL, hit("offer", "o1", "Nieznany rodzaj")) });

    type("hotel");
    await screen.findByText(HOTEL.title);

    const groups = within(screen.getByRole("listbox")).getAllByRole("group");
    expect(groups.map((one) => one.getAttribute("aria-label"))).toEqual([
      "Klienci",
      "Sprawy",
      "Szkice",
      "Zapisz",
    ]);
    expect(screen.queryByText("Nieznany rodzaj")).not.toBeInTheDocument();
    expect(screen.getByText(HOTEL.detail)).toBeVisible();
  });

  it.each([
    [HOTEL, "/klienci/k1"],
    [CAMERAS, "/sprawy/c1"],
    [NOTE, "/szybko?szkic=d1"],
  ])("%#: Enter prowadzi tam, gdzie to jest", async (found, address) => {
    await openBar({ [SEARCH]: hits(found) });

    type("hotel");
    await screen.findByText(found.title);
    press("Enter");

    expect(push).toHaveBeenCalledWith(address);
  });

  it("nie pyta po każdej literze ani o jedną literę", async () => {
    const api = await openBar({ [SEARCH]: hits() });

    for (const text of ["h", "ho", "hot", "hotel"]) type(text);
    await settled();
    type("h");
    await settled();

    expect(api.bodies(SEARCH)).toEqual([{ text: "hotel" }]);
  });

  it("Enter naciśnięty przed odpowiedzią czeka na pierwszy wynik", async () => {
    await openBar({ [SEARCH]: hits(HOTEL) });

    type("hotel");
    press("Enter");

    await waitFor(() => {
      expect(push).toHaveBeenCalledWith("/klienci/k1");
    });
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("filtr zostawia jedną grupę i oddaje fokus polu", async () => {
    await openBar({ [SEARCH]: hits(HOTEL, CAMERAS) });
    type("hotel");
    await screen.findByText(HOTEL.title);

    fireEvent.click(screen.getByRole("button", { name: "Sprawy" }));

    expect(names()[0]).toContain(CAMERAS.title);
    expect(screen.queryByText(HOTEL.title)).not.toBeInTheDocument();
    expect(bar()).toHaveFocus();
  });

  it("filtr da się wybrać z klawiatury, a wyjście z okna je zamyka", async () => {
    await openBar({ [SEARCH]: hits(HOTEL) });
    type("hotel");
    const filter = await screen.findByRole("button", { name: "Klienci" });

    act(() => {
      filter.focus();
    });
    expect(filter).toHaveFocus();
    act(() => {
      screen.getByLabelText("Pole na ekranie").focus();
    });

    expect(screen.queryByRole("listbox")).not.toBeInTheDocument();
  });

  it("awaria mówi, co działa, a ekrany dalej są", async () => {
    await openBar({ [SEARCH]: refuse(404, "error") });

    type("oferty");

    expect(await screen.findByText(/^Nie udało się przeszukać/)).toBeVisible();
    expect(names()[0]).toContain("Oferty");
  });

  it("pusty pasek pamięta, co ostatnio otwarto", async () => {
    await openBar({ [SEARCH]: hits(HOTEL) });
    type("hotel");
    await screen.findByText(HOTEL.title);
    press("Enter");

    act(() => {
      bar().focus();
    });

    expect(screen.getByRole("group", { name: "Ostatnio" })).toHaveTextContent(HOTEL.title);
    expect([localStorage, sessionStorage].map((kept) => JSON.stringify(kept)).join()).not.toContain(
      "Zmyślony",
    );
  });
});
