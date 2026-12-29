import { expect, test } from "@playwright/test";

import { problemsOn } from "./support/accessibility";

test("Strefa otwiera się bez logowania i nie pyta API o pracownika", async ({ page }) => {
  const asked: string[] = [];
  page.on("request", (request) => {
    if (request.url().includes("/api/")) asked.push(request.url());
  });

  await page.goto("/strefa/nie-ma-mnie");

  await expect(page).toHaveURL("/strefa");
  await expect(page.getByRole("heading", { name: "Strefa Klienta" })).toBeVisible();
  await expect(page.locator("html")).toHaveAttribute("data-brand", "client");
  expect(await problemsOn(page)).toEqual([]);
  expect(asked).toEqual([]);
});
