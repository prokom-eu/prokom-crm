import { expect, test } from "@playwright/test";

import { problemsOn } from "./support/accessibility";
import { addCase } from "./support/case";
import { brokenNumbers, overflowing } from "./support/layout";
import { logIn, personWithPhone } from "./support/person";

test("dzień zaczyna się od najpilniejszej sprawy i kończy jej załatwieniem", async ({ page }) => {
  // Handlowiec bez włączonej linii nie zakłada spraw, a właściciel ma wszystkie.
  await logIn(page.request, await personWithPhone({ role: "OWNER" }));
  const title = `Kasa nie drukuje ${String(Date.now())}`;
  await page.goto("/sprawy");
  await addCase(page, title);

  await page.goto("/");
  await expect(page).toHaveURL("/dzis");
  const queue = page.getByRole("list", { name: "Kolejka" });
  const item = queue.getByRole("listitem").filter({ hasText: title });
  await expect(item).toBeVisible();
  await expect(page.getByRole("region", { name: "Wymaga reakcji" })).toBeVisible();
  expect(await problemsOn(page)).toEqual([]);
  for (const width of [390, 1000, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    expect(await overflowing(page)).toEqual([]);
    expect(await brokenNumbers(page)).toEqual([]);
  }
  const answered = page.getByRole("button", { name: `Klient dostał odpowiedź: ${title}` });
  await answered.click();
  await expect(answered).toBeHidden();
});
