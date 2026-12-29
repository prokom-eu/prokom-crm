import { expect, test } from "@playwright/test";

import { problemsOn } from "./support/accessibility";

test("Strefa otwiera się bez logowania i nie pyta API o pracownika", async ({ page }) => {
  const asked: string[] = [];
  page.on("request", (request) => {
    if (request.url().includes("/api/")) asked.push(request.url());
  });

  const blocked: string[] = [];
  page.on("console", (message) => {
    if (message.text().includes("Content Security Policy")) blocked.push(message.text());
  });

  await page.goto("/strefa/nie-ma-mnie");

  await expect(page).toHaveURL("/strefa");
  await expect(page.getByRole("heading", { name: "Strefa Klienta" })).toBeVisible();
  await expect(page.locator("html")).toHaveAttribute("data-brand", "client");
  expect(await problemsOn(page)).toEqual([]);
  expect(asked).toEqual([]);
  expect(blocked).toEqual([]);
  // Kod w nagłówku jest jednorazowy, więc nikt po drodze nie może zapamiętać strony.
  const answer = await page.request.get("/strefa");
  expect(answer.headers()["cache-control"]).toContain("no-store");
});

test("adres przepisany z kartki wielką literą też prowadzi do Strefy", async ({ page }) => {
  await page.goto("/Strefa");
  await expect(page).toHaveURL("/strefa");
});
