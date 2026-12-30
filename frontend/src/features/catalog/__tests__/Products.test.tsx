import { fireEvent, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { refuse } from "@/features/auth/__tests__/fakeApi";

import { ProductsScreen } from "../components/ProductsScreen";
import { button, CAMERA, fill, open, press, TILL } from "./openProducts";

const push = vi.hoisted(() => vi.fn());
vi.mock("next/navigation", () => ({ useRouter: () => ({ push }) }));

const LIST = "GET catalog/products";
const page = (rows: object[], has_more = false) => ({ rows, has_more });

beforeEach(() => {
  push.mockClear();
});

describe("katalog produktów", () => {
  it("prowadzi do karty i mówi, który EAN ma błąd", async () => {
    open(<ProductsScreen />, { [LIST]: page([CAMERA, TILL]) });

    expect(await screen.findByRole("link", { name: /Kamera/ })).toHaveAttribute(
      "href",
      "/katalog/p1",
    );
    expect(screen.getByRole("row", { name: /Kasa/ })).toHaveTextContent("sprawdź numer");
    expect(screen.getByRole("row", { name: /Kamera/ })).not.toHaveTextContent("sprawdź numer");
  });

  it("szuka po przerwie w pisaniu, a nie po każdej literze", async () => {
    const api = open(<ProductsScreen />, { [LIST]: [page([CAMERA, TILL]), page([])] });
    await screen.findByRole("link", { name: /Kamera/ });

    for (const typed of ["r", "ro", "router"]) fill("Szukaj w katalogu", typed);

    expect(await screen.findByText(/Nie ma produktu „router”/)).toBeVisible();
    expect(api.bodies(LIST)).toHaveLength(2);
  });

  it("dokłada następne produkty pod spodem", async () => {
    open(<ProductsScreen />, { [LIST]: [page([CAMERA], true), page([TILL])] });

    fireEvent.click(await button("Pokaż następne"));

    expect(await screen.findByRole("link", { name: /Kasa/ })).toBeVisible();
    expect(screen.getByRole("link", { name: /Kamera/ })).toBeVisible();
    expect(screen.queryByRole("button", { name: "Pokaż następne" })).not.toBeInTheDocument();
  });

  it("nowy produkt otwiera swoją kartę", async () => {
    const api = open(<ProductsScreen />, {
      [LIST]: page([]),
      "POST catalog/products": { id: "p9" },
    });
    const dialog = await press("Dodaj produkt");
    fill("Nazwa", "Router");
    fireEvent.click(dialog.getByRole("button", { name: "Dodaj do katalogu" }));

    await waitFor(() => {
      expect(push).toHaveBeenCalledWith("/katalog/p9");
    });
    expect(api.bodies("POST catalog/products")).toEqual([
      {
        name: "Router",
        brand: "",
        maker_symbol: "",
        ean: "",
        category: "",
        unit: "szt.",
        vat_rate: "23",
      },
    ]);
  });

  it("sklep ogląda, ale nie dodaje", async () => {
    open(<ProductsScreen />, { [LIST]: page([CAMERA]) }, ["catalog.view"]);

    await screen.findByRole("link", { name: /Kamera/ });
    expect(screen.queryByRole("button", { name: "Dodaj produkt" })).not.toBeInTheDocument();
  });

  it("bez prawa wygląda jak zły adres", async () => {
    open(<ProductsScreen />, { [LIST]: refuse(403, "access_denied") }, []);

    expect(await screen.findByText("Nie ma tu takiego ekranu")).toBeVisible();
  });
});
