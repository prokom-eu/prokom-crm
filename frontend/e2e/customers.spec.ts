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

test("szef dodaje klienta, poprawia adres i łączy podwójną kartę", async ({ page }) => {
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
  await page.getByRole("link", { name: "Sprawdź karty" }).click();
  await expect(page.getByRole("radiogroup", { name: "Nazwa", exact: true })).toBeVisible();
  await fitsEverywhere(page);
  await page.getByRole("button", { name: "To ta sama, połącz karty" }).click();
  await expect(page.getByText("Nie ma podwójnych kart")).toBeVisible();
});
