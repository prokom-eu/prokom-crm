import type { Page } from "@playwright/test";

const area = (code: string, name: string, items: [string, string][]) => ({
  code,
  name,
  items: items.map(([label, path]) => ({ module: path.slice(1), label, path })),
});

/** Menu pełnego systemu. Klocków jeszcze nie ma, a rama ma je pomieścić (docs/17-wyglad.md §4). */
export const FULL_MENU = {
  areas: [
    area("today", "Dziś", [
      ["Przegląd dnia", "/"],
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
