import { randomUUID } from "node:crypto";

import { expect, test } from "@playwright/test";

import { problemsOn } from "./support/accessibility";
import { logIn, personWithPhone } from "./support/person";

test("właściciel dodaje usługę i ustala jej nową stawkę", async ({ page }) => {
  await logIn(page.request, await personWithPhone({ role: "OWNER" }));
  await page.goto("/cennik");
  const name = `Montaż próbny ${randomUUID().slice(0, 8)}`;

  await page.getByRole("button", { name: "Dodaj usługę" }).click();
  const dialog = page.getByRole("dialog");
  await dialog.getByLabel("Nazwa").fill(name);
  await dialog.getByLabel("Jednostka").fill("punkt");
  await dialog.getByLabel("Cena netto w zł").fill("1 290,50");
  await dialog.getByLabel("Koszt firmy netto w zł").fill("118");
  await dialog.getByLabel("Przewidywany czas w minutach").fill("90");
  expect(await problemsOn(page)).toEqual([]);
  await dialog.getByRole("button", { name: "Dodaj do cennika" }).click();

  const row = page.getByRole("row", { name });
  await expect(row).toContainText(/1\s290,50\szł/);
  await expect(row).toContainText("1,5 godz.");

  await page.getByRole("button", { name: `Nowa stawka: ${name}` }).click();
  await dialog.getByLabel("Cena netto w zł").fill("1300");
  await dialog.getByRole("button", { name: "Ustal stawkę" }).click();
  await expect(row).toContainText(/1\s300,00\szł/);

  for (const width of [1440, 390]) {
    await page.setViewportSize({ width, height: 900 });
    expect(await problemsOn(page)).toEqual([]);
  }
});

test("sklep widzi cennik bez kosztów i bez przycisków zmiany", async ({ page }) => {
  await logIn(page.request, await personWithPhone({ role: "SHOP" }));
  await page.goto("/cennik");

  await expect(page.getByRole("heading", { name: "Cennik usług", level: 1 })).toBeVisible();
  await expect(page.getByText("Wczytuję cennik")).toBeHidden();
  await expect(page.getByText(/koszt/i)).toHaveCount(0);
  await expect(page.getByRole("button", { name: /Dodaj usługę|Nowa stawka|Popraw/ })).toHaveCount(
    0,
  );
});
