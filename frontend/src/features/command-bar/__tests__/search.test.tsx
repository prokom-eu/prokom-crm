import { act, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { refuse } from "@/features/auth/__tests__/fakeApi";
import { WITH_CAPTURE } from "@/features/capture/__tests__/openCapture";
import { ME, openShell } from "@/features/shell/__tests__/openShell";

const push = vi.fn();
vi.mock("next/navigation", () => ({
  usePathname: () => "/",
  useRouter: () => ({ push }),
}));

const SEARCH = "POST search";
const hit = (kind: string, id: string, title: string, detail = "") => ({ kind, id, title, detail });
const HOTEL = hit("customer", "k1", "Hotel Zmyślony", "Anna Zmyślona, Rabka-Zdrój");
const CAMERAS = hit("case", "c1", "Kamery w hotelu", "S/2027/00001");
const NOTE = hit("draft", "d1", "Pan z hotelu dzwonił", "Anna Testowa");
const hits = (...found: object[]) => ({ hits: found });

const bar = () => screen.getByRole("combobox");
const names = () => screen.getAllByRole("option").map((one) => one.textContent);
const type = (value: string) => fireEvent.change(bar(), { target: { value } });
const press = (key: string) => fireEvent.keyDown(bar(), { key });
const settled = () => act(() => vi.advanceTimersByTimeAsync(150));

async function open(answers: Parameters<typeof openShell>[0]) {
  const me = { ...ME, permissions: ["search.use", "capture.use"] };
  const api = openShell({ "GET menu": WITH_CAPTURE, "GET auth/me": me, ...answers });
  await screen.findByRole("combobox", { name: "Szukaj klienta, sprawy albo ekranu" });
  await waitFor(() => {
    expect(screen.getAllByRole("button", { name: /Szybko/ })[0]).toBeInTheDocument();
  });
  act(() => {
    bar().focus();
  });
  return api;
}

beforeEach(() => {
  vi.useFakeTimers({ shouldAdvanceTime: true });
  push.mockClear();
});
afterEach(() => {
  vi.useRealTimers();
});

describe("szukanie w pasku", () => {
  it("pokazuje klientów, sprawy i szkice, a na końcu zapis nowej sprawy", async () => {
    await open({ [SEARCH]: hits(NOTE, CAMERAS, HOTEL, hit("offer", "o1", "Nieznany rodzaj")) });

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
    await open({ [SEARCH]: hits(found) });

    type("hotel");
    await screen.findByText(found.title);
    press("Enter");

    expect(push).toHaveBeenCalledWith(address);
  });

  it("nie pyta po każdej literze ani o jedną literę", async () => {
    const api = await open({ [SEARCH]: hits() });

    for (const text of ["h", "ho", "hot", "hotel"]) type(text);
    await settled();
    type("h");
    await settled();

    expect(api.bodies(SEARCH)).toEqual([{ text: "hotel" }]);
  });

  it("Enter naciśnięty przed odpowiedzią czeka na pierwszy wynik", async () => {
    await open({ [SEARCH]: hits(HOTEL) });

    type("hotel");
    press("Enter");

    await waitFor(() => {
      expect(push).toHaveBeenCalledWith("/klienci/k1");
    });
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("ekran, którego nazwę ktoś pisze, nie ucieka spod Entera", async () => {
    await open({ [SEARCH]: hits(hit("case", "c2", "Oferty dla szkoły")) });

    type("ofe");
    press("Enter");

    expect(push).toHaveBeenCalledWith("/oferty");
  });

  it("filtr zostawia jedną grupę i oddaje fokus polu", async () => {
    await open({ [SEARCH]: hits(HOTEL, CAMERAS) });
    type("hotel");
    await screen.findByText(HOTEL.title);

    fireEvent.click(screen.getByRole("button", { name: "Sprawy" }));

    expect(names()[0]).toContain(CAMERAS.title);
    expect(screen.queryByText(HOTEL.title)).not.toBeInTheDocument();
    expect(bar()).toHaveFocus();
  });

  it("filtr da się wybrać z klawiatury, a wyjście z okna je zamyka", async () => {
    await open({ [SEARCH]: hits(HOTEL) });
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
    await open({ [SEARCH]: refuse(404, "error") });

    type("oferty");

    expect(await screen.findByText(/^Nie udało się przeszukać/)).toBeVisible();
    expect(names()[0]).toContain("Oferty");
  });

  it("pusty pasek pamięta, co ostatnio otwarto", async () => {
    await open({ [SEARCH]: hits(HOTEL) });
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
