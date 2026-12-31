import type { Locator, Page } from "@playwright/test";

export const menu = (page: Page) => page.getByRole("navigation", { name: "Menu" });
export const bar = (page: Page) =>
  page.getByRole("combobox", { name: "Szukaj, pytaj albo zleć jednym zdaniem" });

export async function box(element: Locator) {
  const found = await element.boundingBox();
  if (!found) throw new Error("Element is not visible");
  return { ...found, right: found.x + found.width, bottom: found.y + found.height };
}

const area = (code: string, name: string, items: [string, string][]) => ({
  code,
  name,
  items: items.map(([label, path]) => ({ module: path.slice(1), label, path })),
});

/** Menu pełnego systemu. Klocków jeszcze nie ma, a rama ma je pomieścić (docs/17-wyglad.md §4). */
export const FULL_MENU = {
  areas: [
    area("today", "Dziś", [
      ["Przegląd dnia", "/dzis"],
      ["Sprawy", "/sprawy"],
      ["Zadania", "/zadania"],
      ["Poczta", "/poczta"],
      ["Połączenia", "/polaczenia"],
      ["Kalendarz", "/kalendarz"],
      ["Rozmowy", "/rozmowy"],
      ["Moje miejsce", "/moje-miejsce"],
      ["Mój pulpit", "/moj-pulpit"],
    ]),
    area("sales", "Sprzedaż", [
      ["Klienci", "/klienci"],
      ["Oferty", "/oferty"],
      ["Szybka oferta", "/szybka-oferta"],
    ]),
    area("shop", "Sklep", [["Zamówienia", "/zamowienia"]]),
    area("delivery", "Realizacja", [["Montaże", "/montaze"]]),
    area("money", "Pieniądze", [["Faktury", "/faktury"]]),
    area("team", "Zespół", [["Czas pracy", "/czas-pracy"]]),
    area("company", "Firma", [["Raporty", "/raporty"]]),
  ],
};

export async function withFullMenu(page: Page) {
  await page.route("**/api/v1/menu", (route) => route.fulfill({ json: FULL_MENU }));
}
