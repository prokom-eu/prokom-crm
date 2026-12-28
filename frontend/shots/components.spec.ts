import { test } from "@playwright/test";

import { shoot } from "./shoot";

test("komponenty", async ({ page }) => {
  await page.goto("/podglad");
  await shoot(page, "komponenty");
});

test("okno i powiadomienie", async ({ page }) => {
  await page.goto("/podglad");
  await page.getByRole("button", { name: "Wyślij ofertę" }).click();
  await shoot(page, "powiadomienie", { fullPage: false });
  await page.getByRole("button", { name: "Usuń szkic" }).click();
  await shoot(page, "okno", { fullPage: false });
});
