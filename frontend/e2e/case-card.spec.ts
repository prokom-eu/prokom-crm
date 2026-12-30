import { randomUUID } from "node:crypto";

import { expect, type Page, test } from "@playwright/test";

import { problemsOn } from "./support/accessibility";
import { addCase, inDays } from "./support/case";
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

test("sprawa od następnego kroku, przez zadanie i komentarz, do zamknięcia", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await logIn(page.request, await personWithPhone({ role: "OWNER", name: "Paulina Próbna" }));
  await page.goto("/sprawy");
  const title = `Alarm w pracowni ${randomUUID().slice(0, 8)}`;
  await addCase(page, title);
  await page.getByRole("link", { name: title }).click();
  await expect(page.getByRole("heading", { name: title, level: 1 })).toBeVisible();

  const dialog = page.getByRole("dialog");
  const save = async (button: string) => {
    await dialog.getByRole("button", { name: button, exact: true }).click();
    await expect(dialog).toBeHidden();
  };
  await page.getByRole("button", { name: "Zmień następny krok" }).click();
  await dialog.getByLabel("Co zrobić").fill("Ustal termin wizji");
  await dialog.getByLabel("Do kiedy").fill(inDays(3));
  await save("Zapisz");
  await expect(page.getByRole("heading", { name: "Ustal termin wizji" })).toBeVisible();

  await page.getByRole("button", { name: "Dodaj zadanie" }).click();
  await dialog.getByLabel("Co zrobić").fill("Zamów czujki");
  await dialog.getByLabel("Do kiedy").fill(inDays(4));
  await dialog.getByRole("radio", { name: "Paulina Próbna" }).first().click();
  await save("Dodaj");
  await page.getByRole("button", { name: "Zrobione: Zamów czujki" }).click();
  await expect(page.getByText("zrobione", { exact: true })).toBeVisible();

  await page.getByRole("button", { name: "Dodaj komentarz" }).click();
  await dialog.getByLabel("Komentarz").fill("Klient prosi o telefon po szesnastej");
  await save("Dodaj");
  await expect(page.getByText("Klient prosi o telefon po szesnastej")).toBeVisible();
  await fitsEverywhere(page);

  await page.getByRole("button", { name: "Przegrana, podaj powód" }).click();
  await dialog.getByRole("button", { name: "Zamknij sprawę" }).click();
  await expect(dialog.getByText("Wybierz powód.")).toBeVisible();
  await dialog.getByRole("radio").first().click();
  await fitsEverywhere(page);
  await save("Zamknij sprawę");
  await expect(page.getByRole("heading", { name: /^Przegrana: / })).toBeVisible();
  await expect(page.getByRole("button", { name: "Otwórz ponownie" })).toBeVisible();
  await fitsEverywhere(page);
});
