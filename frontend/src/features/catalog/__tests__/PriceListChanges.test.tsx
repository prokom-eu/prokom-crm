import { fireEvent, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { done, refuse } from "@/features/auth/__tests__/fakeApi";
import { companyToday } from "@/shared/format";

import { CAMERA, openPriceList, TRAVEL } from "./openPriceList";

const press = async (name: string) => {
  fireEvent.click(await screen.findByRole("button", { name }));
  return within(screen.getByRole("dialog"));
};
const fill = (dialog: Awaited<ReturnType<typeof press>>, values: Record<string, string>) => {
  for (const [label, value] of Object.entries(values))
    fireEvent.change(dialog.getByLabelText(label), { target: { value } });
};
const RATE = {
  "Cena netto w zł": "1 250,50 zł",
  "Koszt firmy netto w zł": "62",
  "Przewidywany czas w minutach": "45",
};

describe("zmiany w cenniku", () => {
  it("dodaje usługę z kwotą wpisaną po polsku", async () => {
    const api = openPriceList([TRAVEL], { "POST catalog/services": { id: "s9" } });
    const dialog = await press("Dodaj usługę");

    fill(dialog, { Nazwa: " Szkolenie ", Jednostka: "godzina", ...RATE });
    fireEvent.click(dialog.getByRole("radio", { name: "Biznes" }));
    fireEvent.click(dialog.getByRole("button", { name: "Dodaj do cennika" }));

    expect(await screen.findByText("Usługa jest w cenniku")).toBeInTheDocument();
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(api.bodies("POST catalog/services")).toEqual([
      {
        service: { name: "Szkolenie", description: "", unit: "godzina", line: "BIZNES" },
        rate: { net: "1250.50", cost_net: "62", minutes: 45 },
      },
    ]);
    expect(api.bodies("GET catalog/services")).toHaveLength(2);
  });

  it("nowa stawka zaczyna od obecnej i od dziś", async () => {
    const api = openPriceList([CAMERA], { "POST catalog/services/s2/rates": { id: "r2" } });
    const dialog = await press("Nowa stawka: Montaż kamery");
    expect(dialog.getByLabelText("Cena netto w zł")).toHaveValue("1290,50");

    fill(dialog, { "Cena netto w zł": "1300" });
    fireEvent.click(dialog.getByRole("button", { name: "Ustal stawkę" }));

    await screen.findByText(/Nowa stawka obowiązuje od/);
    expect(api.bodies("POST catalog/services/s2/rates")).toEqual([
      {
        rate: { net: "1300", cost_net: "118.00", minutes: 90 },
        valid_from: companyToday(),
      },
    ]);
  });

  it("poprawka opisu zostawia stawkę VAT i zna wersję", async () => {
    const api = openPriceList([TRAVEL], { "PUT catalog/services/s1": done });
    const dialog = await press("Popraw opis: Dojazd do klienta");

    fill(dialog, { Nazwa: "Dojazd" });
    fireEvent.click(dialog.getByRole("button", { name: "Zapisz" }));

    await screen.findByText("Opis zapisany");
    expect(api.bodies("PUT catalog/services/s1")).toEqual([
      {
        version: 3,
        service: {
          name: "Dojazd",
          description: "Rabka i okolice",
          unit: "wyjazd",
          line: null,
          vat_rate: "8",
        },
      },
    ]);
  });

  it("błąd kwoty pokazuje przy polu i zostawia wpisany tekst", async () => {
    const wrong = refuse(400, "invalid", { errors: { "rate.net": ["Podaj poprawną liczbę."] } });
    const api = openPriceList([CAMERA], {
      "POST catalog/services/s2/rates": [wrong, { id: "r2" }],
    });
    const dialog = await press("Nowa stawka: Montaż kamery");
    fill(dialog, { "Cena netto w zł": "sto" });
    fireEvent.click(dialog.getByRole("button", { name: "Ustal stawkę" }));

    expect(await dialog.findByText("Podaj poprawną liczbę.")).toBeVisible();
    expect(dialog.getByLabelText("Cena netto w zł")).toHaveValue("sto");

    fireEvent.click(dialog.getByRole("button", { name: "Ustal stawkę" }));
    await screen.findByText(/Nowa stawka obowiązuje od/);
    const [first, second] = api.keys("POST catalog/services/s2/rates");
    expect(second).toBe(first);
  });

  it("cudzą zmianę mówi słowami serwera i wczytuje cennik od nowa", async () => {
    const conflict = refuse(409, "catalog_changed", { title: "Ktoś to właśnie zmienił." });
    const api = openPriceList([TRAVEL], { "PUT catalog/services/s1": conflict });
    const dialog = await press("Popraw opis: Dojazd do klienta");
    fireEvent.click(dialog.getByRole("button", { name: "Zapisz" }));

    expect(await dialog.findByRole("alert")).toHaveTextContent("Ktoś to właśnie zmienił.");
    expect(api.bodies("GET catalog/services")).toHaveLength(2);
  });
});
