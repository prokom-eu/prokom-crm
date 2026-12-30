import { fireEvent, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { done, refuse } from "@/features/auth/__tests__/fakeApi";

import { ProductScreen } from "../components/ProductScreen";
import { ProductsScreen } from "../components/ProductsScreen";
import { button, CAMERA, fill, open, press, TILL } from "./openProducts";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn() }) }));

const LIST = "GET catalog/products";
const CARD = "GET catalog/products/p1";
const page = (rows: object[], has_more = false) => ({ rows, has_more });
const never = () => new Promise<Response>(() => {});
const badName = (name: string) =>
  refuse(400, "invalid", { errors: { [name]: ["Podaj inną nazwę."] } });

describe("katalog w trakcie szukania i po kłopocie", () => {
  it.each(["kamera", ""])(
    "dopóki nie ma odpowiedzi na „%s”, nie mówi, że nic nie znalazł",
    async (next) => {
      const first = next ? page([]) : page([CAMERA]);
      const api = open(<ProductsScreen />, { [LIST]: [first, page([]), never] });
      await screen.findByText(next ? "Katalog jest pusty" : "Kamera zewnętrzna");
      fill("Szukaj w katalogu", "xyz");
      await screen.findByText(/Nie ma produktu „xyz”/);

      fill("Szukaj w katalogu", next || "x");

      await waitFor(() => {
        expect(api.bodies(LIST)).toHaveLength(3);
      });
      expect(screen.queryByText(/Nie ma produktu/)).not.toBeInTheDocument();
      expect(screen.queryByText("Katalog jest pusty")).not.toBeInTheDocument();
    },
  );

  it("mówi, że następna strona się nie wczytała, a wczytane zostają", async () => {
    open(<ProductsScreen />, {
      [LIST]: [page([CAMERA], true), refuse(400, "error"), page([TILL])],
    });

    fireEvent.click(await button("Pokaż następne"));
    expect(await screen.findByRole("alert")).toBeVisible();
    expect(screen.getByRole("link", { name: /Kamera/ })).toBeVisible();

    fireEvent.click(await button("Pokaż następne"));
    expect(await screen.findByRole("link", { name: /Kasa/ })).toBeVisible();
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("po kłopocie z wczytaniem można spróbować jeszcze raz", async () => {
    open(<ProductsScreen />, { [LIST]: [refuse(400, "error"), page([CAMERA])] });

    fireEvent.click(await button("Wczytaj jeszcze raz"));

    expect(await screen.findByRole("link", { name: /Kamera/ })).toBeVisible();
  });

  it.each([
    ["catalog.edit", /Dodaj pierwszy produkt/],
    ["feedback.send", /Produkty dodają handlowcy/],
  ])("pusty katalog mówi osobie z prawem %s, co dalej", async (right, text) => {
    open(<ProductsScreen />, { [LIST]: page([]) }, ["catalog.view", right]);

    expect(await screen.findByText(text)).toBeVisible();
  });
});

describe("błąd w polu", () => {
  it("przy nowym produkcie staje pod nazwą", async () => {
    open(<ProductsScreen />, { [LIST]: page([]), "POST catalog/products": badName("name") });
    const dialog = await press("Dodaj produkt");
    fill("Nazwa", "Router");
    fireEvent.click(dialog.getByRole("button", { name: "Dodaj do katalogu" }));

    expect(await dialog.findByText("Podaj inną nazwę.")).toBeVisible();
  });

  it("przy poprawianiu też", async () => {
    open(<ProductScreen id="p1" />, {
      [CARD]: CAMERA,
      "PUT catalog/products/p1": badName("product.name"),
    });
    const dialog = await press("Popraw dane");
    fireEvent.click(dialog.getByRole("button", { name: "Zapisz" }));

    expect(await dialog.findByText("Podaj inną nazwę.")).toBeVisible();
  });
});

it("okno otwarte zaraz po zapisie zna już nową wersję", async () => {
  const PUT = "PUT catalog/products/p1";
  const renamed = { ...CAMERA, version: 3, name: "Kamera nowa" };
  const api = open(<ProductScreen id="p1" />, { [CARD]: [CAMERA, renamed, renamed], [PUT]: done });

  for (const times of [1, 2]) {
    const dialog = await press("Popraw dane");
    fireEvent.click(dialog.getByRole("button", { name: "Zapisz" }));
    await waitFor(() => {
      expect(api.bodies(PUT)).toHaveLength(times);
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    });
  }

  expect(api.bodies(PUT)).toMatchObject([
    { version: 2, product: { vat_rate: "23" } },
    { version: 3, product: { name: "Kamera nowa" } },
  ]);
});
