import { randomUUID } from "node:crypto";

import { expect, test } from "@playwright/test";

import { addCase, inDays } from "../e2e/support/case";
import { fillNewCustomer, madeUpNip } from "../e2e/support/customer";
import { logIn, personWithPhone } from "../e2e/support/person";
import { shoot } from "./shoot";

test("karta sprawy otwartej i zamkniętej", async ({ page }) => {
  test.slow();
  await logIn(page.request, await personWithPhone({ role: "OWNER" }));
  const customer = `Pracownia Zmyślona ${randomUUID().slice(0, 4)}`;
  await fillNewCustomer(page, customer, madeUpNip());
  await page.getByRole("button", { name: "Dodaj klienta" }).click();
  await expect(page.getByRole("heading", { name: customer, level: 1 })).toBeVisible();
  await page.goto("/sprawy");
  await addCase(page, "Alarm w pracowni", { customer });
  await page.getByRole("link", { name: customer }).click();
  await page.getByRole("button", { name: "kwalifikacja" }).click();
  await expect(page.getByRole("button", { name: "zapytanie" })).toBeVisible();

  const dialog = page.getByRole("dialog");
  const save = async (button: string) => {
    await dialog.getByRole("button", { name: button, exact: true }).click();
    await expect(dialog).toBeHidden();
  };
  await page.getByRole("button", { name: "Popraw dane" }).click();
  await dialog.getByLabel("Czego potrzebuje").fill("Czujki w trzech pokojach i powiadomienie.");
  await dialog.getByLabel("Wartość netto").fill("4 200,50");
  await save("Zapisz");
  for (const [what, day] of [
    ["Zamów czujki", inDays(3)],
    ["Umów montaż", inDays(9, "12:00")],
  ] as const) {
    await page.getByRole("button", { name: "Dodaj zadanie" }).click();
    await dialog.getByLabel("Co zrobić").fill(what);
    await dialog.getByLabel("Do kiedy").fill(day);
    await dialog.getByRole("radio").first().click();
    await save("Dodaj");
  }
  await page.getByRole("button", { name: "Zrobione: Zamów czujki" }).click();
  await page.getByRole("button", { name: "Dodaj obietnicę" }).click();
  await dialog.getByLabel("Co obiecaliśmy").fill("Wyślę propozycję w środę");
  await dialog.getByLabel("Do kiedy").fill(inDays(2, "15:00"));
  await dialog.getByRole("radio").first().click();
  await save("Dodaj");
  await page.getByRole("button", { name: "Dodaj komentarz" }).click();
  await dialog.getByLabel("Komentarz").fill("Najlepiej dzwonić po szesnastej.");
  await save("Dodaj");
  await expect(page.getByText(/^Komentarz dodany/)).toBeHidden({ timeout: 15_000 });
  await page.evaluate(() => {
    window.scrollTo(0, 0);
  });
  await shoot(page, "sprawa");

  await page.getByRole("button", { name: "Przegrana, podaj powód" }).click();
  await shoot(page, "sprawa-zamkniecie", { fullPage: false });
  await dialog.getByRole("radio").first().click();
  await save("Zamknij sprawę");
  await expect(page.getByText(/^Sprawa zamknięta/)).toBeHidden({ timeout: 15_000 });
  await shoot(page, "sprawa-zamknieta");
});
