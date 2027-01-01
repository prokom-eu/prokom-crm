import { expect, type Page, test } from "@playwright/test";

import { problemsOn } from "./support/accessibility";
import { addCase } from "./support/case";
import { fillNewCustomer, madeUpNip } from "./support/customer";
import { overflowing } from "./support/layout";
import { bar } from "./support/menu";
import { logIn, personWithPhone } from "./support/person";

const ask = async (page: Page, text: string) => {
  await page.keyboard.press("Control+k");
  await bar(page).fill(text);
};
const result = (page: Page, group: string) =>
  page.getByRole("group", { name: group, exact: true }).getByRole("option");

test("zdanie w pasku dodaje zadanie dopiero po Enterze i da się je cofnąć", async ({ page }) => {
  await logIn(page.request, await personWithPhone({ role: "OWNER" }));
  const what = `sprawdzić kopie ${madeUpNip()}`;
  await page.goto("/zadania");

  await ask(page, `przypomnij ${what} jutro o 9`);
  await expect(result(page, "Zrób")).toContainText(`Przypomnij: ${what}`);
  await expect(result(page, "Zrób")).toContainText(/jutro.09:00/);
  expect(await problemsOn(page)).toEqual([]);
  await expect(page.getByRole("main").getByText(what)).toHaveCount(0);
  // Propozycja zapisuje się dopiero po chwili na ekranie (docs/22 §1).
  await page.waitForTimeout(400);
  await page.keyboard.press("Enter");
  await expect(page.getByRole("main").getByText(what)).toBeVisible();

  await page.getByRole("button", { name: "Cofnij" }).click();
  await expect(page.getByRole("main").getByText(what)).toHaveCount(0);
});

test("pasek znajduje klienta z literówką, jego sprawę i szkic", async ({ page }) => {
  await logIn(page.request, await personWithPhone({ role: "OWNER" }));
  const nip = madeUpNip();
  // Zmyślone słowo z cyfr NIP: baza e2e trzyma wyniki poprzednich przebiegów.
  const word = Array.from(nip.slice(3))
    .map((digit) => "bdfgklmnrs"[Number(digit)])
    .join("a");
  const name = `Pensjonat ${word}`;
  await fillNewCustomer(page, name, nip);
  await page.getByRole("button", { name: "Dodaj klienta" }).click();
  await expect(page.getByRole("heading", { level: 1, name })).toBeVisible();
  await page.goto("/sprawy");
  await addCase(page, `Kamery ${word}`, { isTaken: false });
  await page.goto("/szybko");
  await page.getByRole("button", { name: "Szybko" }).click();
  await page.getByLabel("Kto i czego potrzebuje").fill(`Telefon od ${word}`);
  await page.getByRole("button", { name: "Zapisz" }).click();
  // Zanim szkic się zapisze, ten sam tekst stoi i w polu, i na liście czekających na wysłanie.
  const saved = page.getByRole("list", { name: "Do uzupełnienia" });
  await expect(saved.getByText(`Telefon od ${word}`)).toBeVisible();

  await ask(page, `${word.slice(0, -1)}x`);
  await expect(result(page, "Klienci")).toContainText(name);
  await expect(result(page, "Sprawy")).toContainText(`Kamery ${word}`);
  await expect(result(page, "Szkice")).toContainText(`Telefon od ${word}`);
  expect(await problemsOn(page)).toEqual([]);
  for (const width of [390, 1000, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    expect(await overflowing(page)).toEqual([]);
  }

  // Skróty stoją obok pola, a Tab ma prowadzić do filtrów, a nie zamykać okno.
  await page.keyboard.press("Tab");
  await expect(page.getByRole("button", { name: "Wszystko" })).toBeFocused();
  await page.keyboard.press("Shift+Tab");
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(/\/klienci\/[0-9a-f-]{36}$/);

  await ask(page, word);
  await result(page, "Szkice").click();
  await expect(page).toHaveURL(/\/szybko\?szkic=/);
  await expect(page.getByRole("list", { name: "Znaleziony szkic" })).toContainText(word);
});
