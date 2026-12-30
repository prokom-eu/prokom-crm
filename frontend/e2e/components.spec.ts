import { expect, test } from "@playwright/test";

import { brokenNumbers, overflowing } from "./support/layout";

const LONG_NAME = "Karczma Watra Wiśniewska-Kowalczyk";

// why: łamanie tekstu i szerokość kart liczy dopiero przeglądarka, jsdom ich nie zna (KA10).
for (const width of [390, 768, 900, 1024, 1280, 1600]) {
  for (const text of ["normal", "largest"]) {
    test(`długie nazwy i kwoty mieszczą się w kartach: ${String(width)} px, ${text}`, async ({
      page,
    }) => {
      await page.setViewportSize({ width, height: 900 });
      await page.goto("/podglad");
      await page.evaluate((size) => {
        document.documentElement.dataset.text = size;
      }, text);

      await expect(page.getByRole("cell", { name: LONG_NAME })).toHaveCount(2);
      expect(await overflowing(page)).toEqual([]);
      expect(await brokenNumbers(page)).toEqual([]);
    });
  }
}

test("przy ograniczonym ruchu nic się nie przesuwa", async ({ page }) => {
  const save = page.getByRole("button", { name: "Wyślij ofertę" });
  const hold = async () => {
    await save.hover();
    await page.mouse.down();
  };
  await page.goto("/podglad");
  await hold();
  // Najpierw widać, że próba w ogóle coś mierzy.
  await expect(save).not.toHaveCSS("transform", "none");
  await page.mouse.up();

  await page.emulateMedia({ reducedMotion: "reduce" });
  await hold();
  await expect(save).toHaveCSS("transform", "none");
  await page.mouse.up();
  await page.getByRole("button", { name: "Usuń szkic" }).click();

  await expect(page.getByRole("dialog")).toHaveCSS("animation-name", "none");
  await expect(page.locator(".shimmer").first()).toHaveCSS("animation-name", "none");
});

test("przy ograniczonej przezroczystości szkło ma pełne tło", async ({ page }) => {
  await page.goto("/podglad");
  const glass = page.locator(".surface-glass");
  await expect(glass).toHaveCSS("backdrop-filter", /blur/);

  // why: Playwright nie ma tego ustawienia, więc podajemy je wprost przeglądarce.
  const browser = await page.context().newCDPSession(page);
  await browser.send("Emulation.setEmulatedMedia", {
    features: [{ name: "prefers-reduced-transparency", value: "reduce" }],
  });

  await expect(glass).toHaveCSS("backdrop-filter", "none");
  await expect(glass).toHaveCSS("background-color", /^rgb\(/);
});
