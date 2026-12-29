import { expect, type Page, test } from "@playwright/test";

import { fillNewCustomer, madeUpNip } from "../e2e/support/customer";
import { logIn, personWithPhone } from "../e2e/support/person";
import { shoot } from "./shoot";

/** Bez dymka „zapisane” i z góry strony: przewinięty zrzut rysuje menu w środku karty. */
async function calm(page: Page) {
  await expect(page.getByText(/^(Klient dodany|Zgoda zapisana)$/)).toBeHidden({ timeout: 15_000 });
  await page.evaluate(() => {
    window.scrollTo(0, 0);
  });
}

test("klienci, nowy klient, karta i podwójne karty", async ({ page }) => {
  test.slow();
  await logIn(page.request, await personWithPhone({ role: "OWNER" }));
  const nip = madeUpNip();
  await fillNewCustomer(page, "Hotel Zmyślony Górski", nip);
  await calm(page);
  await shoot(page, "nowy-klient");
  await page.getByRole("button", { name: "Dodaj klienta" }).click();
  await page.getByRole("button", { name: "Dodaj adres" }).click();
  const dialog = page.getByRole("dialog");
  await dialog.getByLabel("Ulica i numer").fill("Próbna 1");
  await dialog.getByLabel("Miejscowość").fill("Rabka-Zdrój");
  await dialog.getByRole("button", { name: "Dodaj" }).click();
  await page.getByRole("button", { name: /^Zapisz zgodę/ }).click();
  await dialog.getByRole("radio", { name: "Przypomnienia" }).click();
  await dialog.getByRole("radio", { name: "Osobiście" }).click();
  await dialog.getByLabel("Wersja treści zgody").fill("2027-01");
  await shoot(page, "zgoda", { fullPage: false });
  await dialog.getByRole("button", { name: "Zapisz zgodę" }).click();
  await expect(dialog).toBeHidden();
  await calm(page);
  await shoot(page, "klient");

  await fillNewCustomer(page, "Hotel Zmyślony", nip);
  await page.getByRole("button", { name: "Dodaj klienta" }).click();
  await page.getByRole("link", { name: "Sprawdź karty" }).click();
  await expect(page.getByRole("radiogroup", { name: "Nazwa", exact: true })).toBeVisible();
  await calm(page);
  await shoot(page, "podwojne");
  await page.getByRole("link", { name: "Wróć do klientów" }).click();
  await expect(page.getByRole("link", { name: /Hotel Zmyślony Górski/ }).first()).toBeVisible();
  await calm(page);
  await shoot(page, "klienci");
});
