import { expect, test } from "@playwright/test";

import { problemsOn } from "./support/accessibility";
import { withMessages } from "./support/inbox";
import { withFullMenu } from "./support/menu";
import { logIn, personWithPhone } from "./support/person";

test.beforeEach(async ({ page }) => {
  await logIn(page.request, await personWithPhone());
  await withFullMenu(page);
});

for (const width of [320, 1440]) {
  test(`lista mieści się na ekranie i czyta ją czytnik: ${String(width)} px`, async ({ page }) => {
    await withMessages(page);
    await page.setViewportSize({ width, height: 844 });
    await page.goto("/wyglad");

    await page.getByRole("button", { name: "Powiadomienia, nowe: 12" }).click();

    await expect(page.getByRole("dialog").getByRole("listitem")).toHaveCount(3);
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width);
    expect(await problemsOn(page)).toEqual([]);
  });
}

test("prawdziwa skrzynka odpowiada, a odczytanie jej nie psuje", async ({ page }) => {
  await page.goto("/wyglad");
  await page.getByRole("button", { name: /^Powiadomienia/ }).click();

  const list = page.getByRole("dialog", { name: "Powiadomienia" });
  await expect(list.getByRole("listitem").or(list.getByText("Nic nowego")).first()).toBeVisible();
});
