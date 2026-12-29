import { randomInt } from "node:crypto";

import type { Page } from "@playwright/test";

const WEIGHTS = [6, 5, 7, 2, 3, 4, 5, 6, 7];

/** Zmyślony NIP z poprawną cyfrą kontrolną. Na „000” nie zaczyna się żaden prawdziwy. */
export function madeUpNip(): string {
  for (;;) {
    const digits = `000${String(randomInt(1, 10 ** 6)).padStart(6, "0")}`;
    const control = WEIGHTS.reduce((sum, weight, at) => sum + weight * Number(digits[at]), 0) % 11;
    if (control < 10) return `${digits}${String(control)}`;
  }
}

/** Wypełnia ekran nowego klienta. Zapis zostaje dla testu. */
export async function fillNewCustomer(page: Page, name: string, nip: string) {
  await page.goto("/klienci");
  await page.getByRole("link", { name: "Nowy klient" }).click();
  await page.getByLabel("NIP", { exact: true }).fill(nip);
  await page.getByLabel("Nazwa", { exact: true }).fill(name);
  await page.getByLabel("Imię").fill("Anna");
  await page.getByLabel("Nazwisko").fill("Zmyślona");
  await page.getByLabel("Telefon").fill("600 000 000");
  await page.getByLabel("E-mail").fill("anna@example.test");
  await page.getByRole("checkbox", { name: "Biznes" }).check();
}
