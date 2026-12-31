import { randomUUID } from "node:crypto";

import { expect, type Page, test } from "@playwright/test";

import { problemsOn } from "./support/accessibility";
import { addCase } from "./support/case";
import { brokenNumbers, overflowing } from "./support/layout";
import { logIn, personWithPhone } from "./support/person";

const SIZES = [390, 1000, 1100, 1200, 1440];

async function fitsEverywhere(page: Page) {
  expect(await problemsOn(page)).toEqual([]);
  for (const width of SIZES) {
    await page.setViewportSize({ width, height: 900 });
    expect(await overflowing(page)).toEqual([]);
    expect(await brokenNumbers(page)).toEqual([]);
  }
}

test("sprawa przechodzi między etapami myszą i klawiaturą, w obu widokach", async ({ page }) => {
  // Kontrast w połowie pojawiania się okna to nie jest kontrast okna.
  await page.emulateMedia({ reducedMotion: "reduce" });
  await logIn(page.request, await personWithPhone({ role: "OWNER" }));
  await page.goto("/sprawy");
  const title = `Kamera przy magazynie ${randomUUID().slice(0, 8)}`;
  await addCase(page, title);
  await page.getByLabel("Numer albo temat").fill(title);
  const move = page.getByRole("button", { name: `Przenieś: ${title}` });
  const stage = (name: string) => page.getByRole("group", { name, exact: true });
  await expect(stage("zapytanie").getByText(title)).toBeVisible();
  await fitsEverywhere(page);

  // Bez NIP i opisu sprawa nie przejdzie do oferty: karta wraca, a okno mówi, czego brakuje.
  await stage("zapytanie").getByText(title).dragTo(stage("oferta"));
  const dialog = page.getByRole("dialog");
  await expect(dialog.getByText(/NIP/)).toBeVisible();
  await fitsEverywhere(page);
  await page.keyboard.press("Escape");
  await expect(stage("zapytanie").getByText(title)).toBeVisible();

  await move.focus();
  await page.keyboard.press("Enter");
  // Radix ustawia fokus na przycisku zamknięcia, a dalej prowadzi już sam Tab.
  await page.keyboard.press("Tab");
  await page.keyboard.press("Space");
  await expect(dialog.getByRole("radio", { name: "kwalifikacja" })).toBeChecked();
  await page.keyboard.press("Tab");
  await page.keyboard.press("Enter");
  await expect(stage("kwalifikacja").getByText(title)).toBeVisible();
  await expect(move).toBeFocused();

  await stage("kwalifikacja").getByText(title).dragTo(stage("zapytanie"));
  await expect(stage("zapytanie").getByText(title)).toBeVisible();
  await expect(dialog).toBeHidden();

  await page.getByRole("radio", { name: "Lista" }).click();
  await expect(page.getByRole("table", { name: "Sprawy" }).getByText(title)).toBeVisible();
  await fitsEverywhere(page);
  await page.reload();
  await expect(page.getByRole("radio", { name: "Lista" })).toBeChecked();
});

test("zapisany widok wraca po ponownym wejściu, a po usunięciu znika", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  // Długi wyraz bez spacji nie może wyjść poza telefon.
  const name = `Moja lista ${"x".repeat(45)}`;
  await logIn(page.request, await personWithPhone({ role: "OWNER" }));
  await page.goto("/sprawy?widok=list&czyje=MINE");
  await page.getByRole("button", { name: "Zapisz ten widok" }).click();
  await page.getByLabel("Nazwa").fill(name);
  await page.getByRole("button", { name: "Zapisz", exact: true }).click();
  const saved = page
    .getByRole("radiogroup", { name: "Twoje widoki" })
    .getByRole("radio", { name });
  await expect(saved).toBeChecked();
  await fitsEverywhere(page);

  await page.goto("/sprawy");
  await expect(saved).not.toBeChecked();
  await saved.click();
  await expect(page.getByRole("radio", { name: "Lista", exact: true })).toBeChecked();
  await expect(page.getByRole("radio", { name: "Moje", exact: true })).toBeChecked();

  await page.getByRole("button", { name: `Usuń widok „${name}”` }).click();
  await expect(saved).toBeHidden();
});
