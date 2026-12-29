import { expect, test } from "@playwright/test";

import { withFullMenu } from "../e2e/support/menu";
import { logIn, personWithPhone } from "../e2e/support/person";
import { shoot } from "./shoot";

test.beforeEach(async ({ page }) => {
  await logIn(page.request, await personWithPhone());
});

test("rama z pełnym menu", async ({ page }) => {
  await withFullMenu(page);
  await page.goto("/");
  await expect(page.getByRole("main").getByRole("link", { name: "Oferty" })).toBeVisible();
  await shoot(page, "start", { fullPage: false });

  await page.goto("/wiecej");
  await expect(page.getByRole("main").getByRole("link", { name: "Oferty" })).toBeVisible();
  await shoot(page, "wiecej", { fullPage: false });

  await page.keyboard.press("Control+k");
  await page.keyboard.type("o");
  await expect(page.getByRole("listbox")).toBeVisible();
  await shoot(page, "pasek", { fullPage: false });
});

test("stany", async ({ page, context }) => {
  await page.goto("/");
  await expect(page.getByText("Twoje miejsce jest gotowe")).toBeVisible();
  await shoot(page, "start-pusty", { fullPage: false });

  await page.goto("/nie-ma-mnie");
  await context.setOffline(true);
  await expect(page.getByText(/Nie ma internetu/)).toBeVisible();
  await shoot(page, "brak-ekranu-i-sieci", { fullPage: false });
  await context.setOffline(false);

  await page.getByRole("button", { name: "Uwaga" }).click();
  await shoot(page, "uwaga", { fullPage: false });
});

test("Strefa", async ({ page }) => {
  await page.goto("/strefa");
  await shoot(page, "strefa", { fullPage: false });
});
