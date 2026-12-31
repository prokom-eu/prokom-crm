import { expect, type Page, test } from "@playwright/test";

import { problemsOn } from "./support/accessibility";
import { inDays } from "./support/case";
import { madeUpNip } from "./support/customer";
import { brokenNumbers, overflowing } from "./support/layout";
import { logIn, personWithPhone } from "./support/person";

const card = (page: Page, text: string) =>
  page
    .getByRole("list", { name: "Do uzupełnienia" })
    .getByRole("listitem")
    .filter({ hasText: text });

async function capture(page: Page, text: string) {
  await page.goto("/szybko");
  await page.getByRole("button", { name: "Szybki zapis" }).click();
  await page.getByLabel("Kto i czego potrzebuje").fill(text);
  await page.getByRole("button", { name: "Zapisz" }).click();
  await expect(card(page, text)).toBeVisible();
}

test.beforeEach(async ({ page }) => {
  // Handlowiec bez włączonej linii nie zakłada spraw, a właściciel ma wszystkie.
  await logIn(page.request, await personWithPhone({ role: "OWNER" }));
});

test("szkic staje się sprawą z nowym klientem bez przepisywania danych", async ({ page }) => {
  const nip = madeUpNip();
  const text = `Kamery na parking dla NIP ${nip}`;
  await capture(page, text);
  await card(page, text).getByRole("button", { name: "Dokończ" }).click();
  const dialog = page.getByRole("dialog");
  await expect(dialog.getByLabel("O co chodzi")).toHaveValue(text);
  await dialog.getByRole("radio", { name: "Biznes", exact: true }).click();
  await dialog.getByRole("radio", { name: "Nowy klient" }).click();
  await expect(dialog.getByLabel("NIP", { exact: true })).toHaveValue(nip);
  await dialog.getByLabel("Nazwa", { exact: true }).fill(`Parking Zmyślony ${nip}`);
  expect(await problemsOn(page)).toEqual([]);
  for (const width of [390, 1000, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    expect(await overflowing(page)).toEqual([]);
    expect(await brokenNumbers(page)).toEqual([]);
  }
  await dialog.getByRole("button", { name: "Dokończ" }).click();

  await expect(page).toHaveURL(/\/sprawy\/[0-9a-f-]{36}$/);
  await expect(page.getByRole("heading", { level: 1, name: text })).toBeVisible();
  await expect(page.getByRole("link", { name: `Parking Zmyślony ${nip}` })).toBeVisible();
  await page.goto("/szybko");
  await expect(page.getByText("Nic nie czeka na dokończenie.")).toBeVisible();
});

test("szkic staje się zadaniem, a pomyłkę odrzuca się z powodem", async ({ page }) => {
  await capture(page, "Oddzwonić w sprawie drukarki");
  await capture(page, "asdf");
  await card(page, "asdf").getByRole("button", { name: "Odrzuć" }).click();
  await page.getByLabel("Powód").fill("pomyłka");
  await page.getByRole("dialog").getByRole("button", { name: "Odrzuć" }).click();
  await expect(card(page, "asdf")).toBeHidden();

  await card(page, "Oddzwonić").getByRole("button", { name: "Dokończ" }).click();
  const dialog = page.getByRole("dialog");
  await dialog.getByRole("radio", { name: "Zadanie" }).click();
  await dialog.getByLabel("Do kiedy").fill(inDays(1));
  await dialog.getByRole("radio", { name: "Uzupełnię później" }).click();
  await dialog.getByRole("button", { name: "Dokończ" }).click();
  await expect(page.getByText("Nic nie czeka na dokończenie.")).toBeVisible();
  await page.goto("/zadania");
  await expect(page.getByText("Oddzwonić w sprawie drukarki").first()).toBeVisible();
});

test("godzina przypomnień zostaje po odświeżeniu", async ({ page }) => {
  await page.goto("/szybko");
  await page.getByRole("button", { name: "Zmień godzinę" }).click();
  await page.getByLabel("Godzina", { exact: true }).fill("14:30");
  await page.getByRole("dialog").getByRole("button", { name: "Zapisz" }).click();
  await page.reload();
  await expect(page.getByText("przypominamy Ci o 14:30")).toBeVisible();
});
