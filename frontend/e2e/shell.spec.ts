import { expect, type Locator, type Page, test } from "@playwright/test";

import { problemsOn } from "./support/accessibility";
import { withFullMenu } from "./support/menu";
import { logIn, personWithPhone } from "./support/person";

const menu = (page: Page) => page.getByRole("navigation", { name: "Menu" });
const bar = (page: Page) => page.getByRole("combobox", { name: "Przejdź do ekranu" });

async function box(element: Locator) {
  const found = await element.boundingBox();
  if (!found) throw new Error("Element is not visible");
  return { ...found, right: found.x + found.width, bottom: found.y + found.height };
}

test.beforeEach(async ({ page }) => {
  await logIn(page.request, await personWithPhone());
  await withFullMenu(page);
});

for (const height of [700, 900, 1400]) {
  test(`menu ma pełną wysokość okna i niczego nie ucina: ${String(height)} px`, async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1440, height });
    await page.goto("/wyglad");
    await menu(page).getByRole("button", { name: "Dziś" }).click();

    expect(await box(menu(page))).toMatchObject({ y: 0, height });
    const elements = menu(page).getByRole("button").or(menu(page).getByRole("link"));
    expect(await elements.count()).toBeGreaterThan(16);
    for (const element of await elements.all()) {
      const { y, bottom } = await box(element);
      expect(y).toBeGreaterThanOrEqual(0);
      expect(bottom).toBeLessThanOrEqual(height);
    }
    // Nic nie jest schowane pod przewijaniem.
    const hidden = await menu(page)
      .locator("ul, div")
      .evaluateAll((all) => all.filter((one) => one.scrollHeight > one.clientHeight + 1).length);
    expect(hidden).toBe(0);
  });
}

test("szerokość menu zmienia mysz i klawiatura, a zostaje po odświeżeniu", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/wyglad");
  const handle = page.getByRole("separator", { name: "Szerokość menu" });
  const start = await box(handle);

  const saved = page.waitForResponse((answer) => answer.request().method() === "PUT");
  await page.mouse.move(start.x + start.width / 2, start.y + 20);
  await page.mouse.down();
  await page.mouse.move(400, start.y + 20, { steps: 4 });
  await page.mouse.up();
  await saved;
  expect((await box(menu(page))).width).toBe(400);

  const savedAgain = page.waitForResponse((answer) => answer.request().method() === "PUT");
  await handle.press("ArrowRight");
  await savedAgain;
  await page.reload();
  expect((await box(menu(page))).width).toBe(410);
});

test("Ctrl K, strzałki i Enter prowadzą do ekranu, a Escape oddaje fokus", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/konto");
  const field = page.getByLabel("Nazwa urządzenia");
  await field.focus();
  await page.keyboard.press("Control+k");
  await expect(bar(page)).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(field).toBeFocused();

  await page.keyboard.press("Control+k");
  await page.keyboard.type("wygl");
  await expect(page.getByRole("option", { selected: true })).toContainText("Wygląd");
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL("/wyglad");
});

for (const width of [1440, 1680, 2200]) {
  test(`okno paska sięga od pola do końca skrótów: ${String(width)} px`, async ({ page }) => {
    // Okno pojawia się płynnie, a mierzymy je na miejscu.
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.setViewportSize({ width, height: 900 });
    await page.goto("/wyglad");
    const shortcuts = page.getByRole("navigation", { name: "Najczęstsze ekrany" });
    await expect(shortcuts).toBeVisible();
    const field = await box(bar(page).locator(".."));

    await page.keyboard.press("Control+k");
    const results = await box(page.getByRole("listbox").locator(".."));

    expect(Math.abs(results.x - field.x)).toBeLessThanOrEqual(1);
    expect(Math.abs(results.right - (await box(shortcuts)).right)).toBeLessThanOrEqual(1);
  });
}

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

test("pasek przeglądarki ma kolor strony, także po zmianie trybu", async ({ page }) => {
  await page.goto("/wyglad");
  const colors = () =>
    page.evaluate(() => [
      document.querySelector<HTMLMetaElement>("meta[name=theme-color]")?.content,
      getComputedStyle(document.body).backgroundColor,
    ]);
  for (const mode of ["Ciemny", "Jasny"]) {
    await page.getByRole("radio", { name: mode }).click();
    await expect.poll(async () => new Set(await colors()).size).toBe(1);
  }
});

test("nieznany adres zostaje w ramie panelu", async ({ page }) => {
  await page.goto("/nie-ma-mnie");

  await expect(page.getByRole("heading", { name: "Nie ma tu takiego ekranu" })).toBeVisible();
  await expect(menu(page)).toBeVisible();
});

test("zły adres wśród gotowych plików nie omija polityki skryptów", async ({ page }) => {
  const answer = await page.request.get("/_next/static/nie-ma/mnie");
  expect(answer.headers()["content-security-policy"]).toBe("default-src 'none'");
});

for (const colorScheme of ["light", "dark"] as const) {
  test(`rama nie ma błędów dostępności: ${colorScheme}`, async ({ page }) => {
    await page.emulateMedia({ colorScheme, reducedMotion: "reduce" });
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/");
    await expect(page.getByRole("main").getByRole("link", { name: "Oferty" })).toBeVisible();
    expect(await problemsOn(page)).toEqual([]);

    await page.keyboard.press("Control+k");
    await expect(page.getByRole("listbox")).toBeVisible();
    expect(await problemsOn(page)).toEqual([]);
    await page.keyboard.press("Escape");

    await page.getByRole("button", { name: "Uwaga" }).click();
    await expect(page.getByRole("dialog", { name: "Uwaga do tego ekranu" })).toBeVisible();
    expect(await problemsOn(page)).toEqual([]);
    await page.keyboard.press("Escape");

    await page.setViewportSize({ width: 1024, height: 768 });
    await menu(page).getByRole("button", { name: "Firma" }).click();
    await expect(menu(page).getByRole("link", { name: "Raporty" })).toBeVisible();
    expect(await problemsOn(page)).toEqual([]);

    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/wiecej");
    await expect(page.getByRole("main").getByRole("link", { name: "Oferty" })).toBeVisible();
    expect(await problemsOn(page)).toEqual([]);
  });
}
