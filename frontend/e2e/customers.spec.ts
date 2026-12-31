import { expect, type Page, test } from "@playwright/test";

import { problemsOn } from "./support/accessibility";
import { fillNewCustomer, madeUpNip } from "./support/customer";
import { brokenNumbers, overflowing } from "./support/layout";
import { logIn, personWithPhone } from "./support/person";

async function fitsEverywhere(page: Page) {
  expect(await problemsOn(page)).toEqual([]);
  for (const width of [390, 1000, 1100, 1200, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    expect(await overflowing(page)).toEqual([]);
    expect(await brokenNumbers(page)).toEqual([]);
  }
}

/** Ścieżka 3 z docs/11 §5. Danych z GUS jeszcze nie ma, więc nazwę wpisuje człowiek. */
test("nowy klient po NIP, ostrzeżenie o podwójnej karcie i jej połączenie", async ({ page }) => {
  await logIn(page.request, await personWithPhone({ role: "OWNER" }));
  const nip = madeUpNip();
  const name = `Pensjonat Próbny z bardzo długą nazwą ${nip}`;

  await fillNewCustomer(page, name, nip);
  await fitsEverywhere(page);
  await page.getByRole("button", { name: "Dodaj klienta" }).click();

  await expect(page.getByRole("heading", { name, level: 1 })).toBeVisible();
  await expect(page.getByRole("link", { name: /^600\s000\s000$/ })).toHaveAttribute(
    "href",
    "tel:+48600000000",
  );
  await page.getByRole("button", { name: "Dodaj adres" }).click();
  const dialog = page.getByRole("dialog");
  await dialog.getByLabel("Miejscowość").fill("Rabka-Zdrój");
  await dialog.getByRole("button", { name: "Dodaj" }).click();
  await expect(page.getByText("Rabka-Zdrój")).toBeVisible();
  await fitsEverywhere(page);

  await fillNewCustomer(page, `${name} bis`, nip);
  await page.getByRole("button", { name: "Dodaj klienta" }).click();
  await expect(page.getByRole("heading", { name: `${name} bis`, level: 1 })).toBeVisible();
  const second = page.url();
  await page.getByRole("link", { name: "Sprawdź karty" }).click();
  await expect(page.getByText(/Zgadza się: .*ten sam NIP/)).toBeVisible();
  await expect(page.getByRole("radiogroup", { name: "Nazwa", exact: true })).toBeVisible();
  await fitsEverywhere(page);
  await page.getByRole("button", { name: "To ta sama, połącz karty" }).click();
  await expect(page.getByText("Nie ma podwójnych kart")).toBeVisible();

  // Stary adres drugiej karty prowadzi do tej, która została.
  await page.goto(second);
  await expect(page.getByRole("heading", { name, level: 1, exact: true })).toBeVisible();
  await expect(page.getByText("Rabka-Zdrój")).toBeVisible();
});
