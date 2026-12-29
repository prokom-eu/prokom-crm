import { randomUUID } from "node:crypto";

import { expect, test } from "@playwright/test";

import { problemsOn } from "./support/accessibility";
import { brokenNumbers, overflowing } from "./support/layout";
import { logIn, personWithPhone } from "./support/person";

test("handlowiec dodaje produkt, wpisuje cenę zakupu i znajduje go w katalogu", async ({
  page,
}) => {
  await logIn(page.request, await personWithPhone());
  await page.goto("/katalog");
  const name = `Router próbny z długą nazwą handlową i modelem ${randomUUID().slice(0, 8)}`;

  await page.getByRole("button", { name: "Dodaj produkt" }).click();
  const dialog = page.getByRole("dialog");
  await dialog.getByLabel("Nazwa").fill(name);
  await dialog.getByLabel("Numer EAN").fill("5901234123458");
  expect(await problemsOn(page)).toEqual([]);
  await dialog.getByRole("button", { name: "Dodaj do katalogu" }).click();

  await expect(page.getByRole("heading", { name, level: 1 })).toBeVisible();
  await expect(page.getByText("Ten numer EAN ma błąd")).toBeVisible();
  await page.getByRole("button", { name: "Wpisz cenę zakupu" }).click();
  await dialog.getByLabel("Cena netto w zł").fill("1 159,90");
  await dialog.getByRole("button", { name: "Zapisz cenę" }).click();
  await expect(page.getByRole("row", { name: /1\s159,90\szł/ })).toContainText("liczy się dziś");
  for (const width of [1440, 390]) {
    await page.setViewportSize({ width, height: 900 });
    expect(await problemsOn(page)).toEqual([]);
  }

  await page.getByRole("link", { name: "Wróć do katalogu" }).click();
  await page.getByLabel("Szukaj w katalogu").fill(name.slice(-8));
  await expect(page.getByRole("main").getByRole("row")).toHaveCount(2);
  await expect(page.getByRole("link", { name })).toBeVisible();
  expect(await problemsOn(page)).toEqual([]);
  for (const width of [390, 1000, 1100, 1200, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    expect(await overflowing(page)).toEqual([]);
    expect(await brokenNumbers(page)).toEqual([]);
  }
});
