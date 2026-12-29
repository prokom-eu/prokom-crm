import { expect, test } from "@playwright/test";

import { bar, box, menu, withFullMenu } from "./support/menu";
import { logIn, personWithPhone } from "./support/person";

test.beforeEach(async ({ page }) => {
  await logIn(page.request, await personWithPhone());
  await withFullMenu(page);
});

test("na telefonie wszystko mieści się w ekranie, a pasek jest pod lupą", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/wiecej");
  await expect(menu(page)).toBeHidden();
  await expect(page.getByRole("navigation", { name: "Skróty" })).toBeVisible();
  await expect(page.getByRole("main").getByRole("link", { name: "Oferty" })).toBeVisible();
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  );
  expect(overflow).toBe(0);

  await page.getByRole("button", { name: "Szukaj ekranu" }).click();
  await expect(bar(page)).toBeFocused();
  // Okno jest nad paskiem na dole, więc widać je do samego końca.
  await page.getByRole("option", { name: "Wygląd" }).scrollIntoViewIfNeeded();
  await page.getByRole("option", { name: "Wygląd" }).click();
  await expect(page).toHaveURL("/wyglad");
});

test.describe("dotyk", () => {
  test.use({ hasTouch: true, viewport: { width: 390, height: 844 } });

  test("dotknięcie obok paska zamyka go i nie naciska tego, co pod nim", async ({ page }) => {
    await page.goto("/konto");
    const logout = page.getByRole("button", { name: "Wyloguj się" });
    await logout.scrollIntoViewIfNeeded();
    const { x, y, width, height } = await box(logout);
    await page.getByRole("button", { name: "Szukaj ekranu" }).click();
    await bar(page).fill("nie ma takiego");

    await page.touchscreen.tap(x + width / 2, y + height / 2);

    await expect(bar(page)).toBeHidden();
    await expect(page).toHaveURL("/konto");
    await expect(logout).toBeVisible();
  });
});
