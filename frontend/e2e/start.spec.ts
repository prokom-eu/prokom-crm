import { expect, test } from "@playwright/test";

import { logIn, personWithPhone } from "./support/person";

// Sprawdza to, czego nie widać niżej: że zbudowana strona, przekazywanie /api i Django działają razem pod polityką CSP.
test("strona startowa panelu rozmawia z API", async ({ page }) => {
  const problems: string[] = [];
  page.on("console", (message) => {
    if (message.type() === "error") problems.push(`${message.text()} ${message.location().url}`);
  });
  page.on("pageerror", (error) => problems.push(error.message));

  await logIn(page.request, await personWithPhone());

  const response = await page.goto("/");

  await expect(page.getByRole("heading", { name: "Dzień dobry, Paulina" })).toBeVisible();
  await expect(page.getByRole("main").getByRole("link", { name: "Cennik usług" })).toBeVisible();
  expect(response?.headers()["content-security-policy"]).toContain("frame-ancestors 'none'");
  expect(response?.headers()).not.toHaveProperty("x-powered-by");
  expect(problems).toEqual([]);
});
