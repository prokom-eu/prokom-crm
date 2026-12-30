import { randomUUID } from "node:crypto";

import { expect, test } from "@playwright/test";

import { addCase } from "../e2e/support/case";
import { fillNewCustomer, madeUpNip } from "../e2e/support/customer";
import { logIn, personWithPhone } from "../e2e/support/person";
import { shoot } from "./shoot";

test("sprawy: tablica, lista, nowa sprawa i brakujący warunek", async ({ page }) => {
  test.slow();
  await logIn(page.request, await personWithPhone({ role: "OWNER" }));
  const customer = `Pensjonat Zmyślony ${randomUUID().slice(0, 4)}`;
  await fillNewCustomer(page, customer, madeUpNip());
  await page.getByRole("button", { name: "Dodaj klienta" }).click();
  await expect(page.getByRole("heading", { name: customer, level: 1 })).toBeVisible();
  await page.goto("/sprawy");
  await addCase(page, "Zasięg w nowym skrzydle", { customer });
  await addCase(page, "Kasa do budki z goframi", { isTaken: false });
  await addCase(page, "Kamera przy magazynie", { customer });

  await page
    .getByRole("button", { name: "Przenieś: Kamera przy magazynie", exact: true })
    .first()
    .click();
  const dialog = page.getByRole("dialog");
  await dialog.getByRole("radio", { name: "wdrożenie" }).click();
  await dialog.getByRole("button", { name: "Przenieś" }).click();
  await expect(dialog.getByRole("alert")).toBeVisible();
  await shoot(page, "sprawy-warunek", { fullPage: false });
  await dialog.getByRole("button", { name: "Zamknij" }).click();

  await page.getByRole("button", { name: "Nowa sprawa" }).click();
  await shoot(page, "nowa-sprawa", { fullPage: false });
  await dialog.getByRole("button", { name: "Zamknij" }).click();

  await expect(page.getByText(/^Prowadzisz tę sprawę/)).toBeHidden({ timeout: 15_000 });
  await shoot(page, "sprawy");
  await page.getByRole("radio", { name: "Lista" }).click();
  await shoot(page, "sprawy-lista");

  
  for (const [address, name] of [
    ["?stan=WON", "Wygrane"],
    ["?widok=list&czyje=MINE", "Moja lista"],
  ] as const) {
    await page.goto(`/sprawy${address}`);
    await page.getByRole("button", { name: "Zapisz ten widok" }).click();
    await dialog.getByLabel("Nazwa").fill(name);
    await dialog.getByRole("button", { name: "Zapisz" }).click();
    await expect(dialog).toBeHidden();
  }
  await expect(page.getByText(/^Widok zapisany/)).toBeHidden({ timeout: 15_000 });
  await shoot(page, "sprawy-widoki", { fullPage: false });
});
