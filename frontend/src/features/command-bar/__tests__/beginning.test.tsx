import { fireEvent, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { refuse } from "@/features/auth/__tests__/fakeApi";
import { CASE, day } from "@/features/today/__tests__/openToday";

import { bar, hits, HOTEL, names, openBar, PARSE, SEARCH, type, understood } from "./openBar";

const push = vi.fn();
vi.mock("next/navigation", () => ({
  usePathname: () => "/",
  useRouter: () => ({ push }),
}));
beforeEach(() => {
  push.mockClear();
});
const AMOUNT = { amount: { net: "1200.00", vat: "276.00", gross: "1476.00" } };

describe("pusty pasek", () => {
  it("zaczyna od najpilniejszej rzeczy i pokazuje przykłady zdań", async () => {
    await openBar({ "GET today": day([CASE]) }, ["today.view", "tasks.edit", "customers.edit"]);

    await screen.findByRole("group", { name: "Zacznij od tego" });

    expect(names()[0]).toContain(CASE.title);
    expect(names().slice(1).join()).toMatch(/przypomnij.*zadanie.*zadzwoń.*1200 netto/);
    fireEvent.click(screen.getAllByRole("option")[0] as HTMLElement);
    expect(push).toHaveBeenCalledWith(`/sprawy/${CASE.case?.id ?? ""}`);
  });

  it("nie podpowiada zdań, których ta osoba nie wykona", async () => {
    await openBar({});

    expect(names()).toEqual([expect.stringContaining("1200 netto")]);
  });

  it("przykład wpisuje się w pole i niczego nie robi", async () => {
    await openBar({ [SEARCH]: hits(), [PARSE]: understood("amount", AMOUNT) });

    fireEvent.click(screen.getByRole("option", { name: /1200 netto/ }));

    expect(bar()).toHaveValue("1200 netto");
    expect(bar()).toHaveFocus();
  });
});

describe("kwota", () => {
  it.each([
    ["1200 netto", "1476,00"],
    ["1476 brutto", "1200,00"],
  ])("„%s” pokazuje drugą kwotę z serwera i ją kopiuje", async (text, copied) => {
    const writeText = vi.fn(() => Promise.resolve());
    vi.stubGlobal("navigator", Object.assign(navigator, { clipboard: { writeText } }));
    await openBar({ [SEARCH]: hits(), [PARSE]: understood("amount", AMOUNT) });

    type(text);
    const answer = await screen.findByRole("group", { name: "Odpowiedź" });
    expect(answer).toHaveTextContent(/1\s200,00\szł netto to 1\s476,00\szł brutto/);
    fireEvent.click(screen.getAllByRole("option")[0] as HTMLElement);

    await waitFor(() => {
      expect(writeText).toHaveBeenCalledWith(copied);
    });
    expect(await screen.findByText("Kwota skopiowana")).toBeVisible();
  });
});

describe("gdy odpowie tylko połowa", () => {
  it("są wyniki bez rozpoznanego zdania", async () => {
    await openBar({ [SEARCH]: hits(HOTEL), [PARSE]: refuse(500, "error") });

    type("hotel");

    expect(await screen.findByText(HOTEL.title)).toBeVisible();
    expect(screen.queryByText(/^Nie udało się przeszukać/)).not.toBeInTheDocument();
  });

  it("jest rozpoznane zdanie, a pasek mówi, czego nie sprawdził", async () => {
    await openBar({ [SEARCH]: refuse(400, "error"), [PARSE]: understood("amount", AMOUNT) });

    type("1200 netto");

    expect(await screen.findByRole("group", { name: "Odpowiedź" })).toBeVisible();
    expect(screen.getByText(/^Nie udało się przeszukać/)).toBeVisible();
  });
});
