import { fireEvent, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { done } from "@/features/auth/__tests__/fakeApi";

import { ProductScreen } from "../components/ProductScreen";
import { CAMERA, fill, open, press, PRICES } from "./openProducts";

describe("karta produktu", () => {
  const CARD = "GET catalog/products/p1";
  const withPrices = { ...CAMERA, prices: PRICES, current_price_id: "c1" };

  it("pokazuje dane, parametry i którą cenę liczymy dziś", async () => {
    open(<ProductScreen id="p1" />, { [CARD]: withPrices });

    expect(await screen.findByText("4 Mpx")).toBeVisible();
    const [, later, now] = screen.getAllByRole("row");
    expect(later).toHaveTextContent(/170,00\s€.*05\.01\.2099/);
    expect(later).not.toHaveTextContent("liczy się dziś");
    expect(now).toHaveTextContent(/165,00\szł.*liczy się dziś.*Hurtownia Próbna.*faktura/);
  });

  it("bez prawa do kosztów nie wspomina o cenach zakupu", async () => {
    open(<ProductScreen id="p1" />, { [CARD]: CAMERA }, ["catalog.view", "catalog.edit"]);

    await screen.findByText("4 Mpx");
    expect(screen.queryByText(/cen/i)).not.toBeInTheDocument();
  });

  it("poprawka danych oddaje parametry nietknięte", async () => {
    const api = open(<ProductScreen id="p1" />, {
      [CARD]: withPrices,
      "PUT catalog/products/p1": done,
    });
    const dialog = await press("Popraw dane");
    fill("Marka", "Inna");
    fireEvent.click(dialog.getByRole("button", { name: "Zapisz" }));

    await screen.findByText("Dane zapisane");
    expect(api.bodies("PUT catalog/products/p1")).toMatchObject([
      { version: 2, product: { brand: "Inna", ean: CAMERA.ean, parameters: CAMERA.parameters } },
    ]);
  });

  it("nowa cena zakupu zna źródło i koniec, jeśli go ma", async () => {
    const PRICE = "POST catalog/products/p1/prices";
    const api = open(<ProductScreen id="p1" />, { [CARD]: withPrices, [PRICE]: { id: "c3" } });
    const dialog = await press("Wpisz cenę zakupu");
    fill("Cena netto w zł", "159,90");
    fill("Obowiązuje od", "2027-01-04");
    fireEvent.click(dialog.getByRole("radio", { name: "cennik hurtowni" }));
    fireEvent.click(dialog.getByRole("button", { name: "Zapisz cenę" }));

    await screen.findByText("Cena zakupu zapisana");
    expect(api.bodies(PRICE)).toEqual([
      {
        net: "159.90",
        supplier: "",
        source: "PRICE_LIST",
        valid_from: "2027-01-04",
        valid_to: null,
      },
    ]);
  });
});
