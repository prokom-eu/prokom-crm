import { expect, type Page, test } from "@playwright/test";

const LONG_NAME = "Karczma Watra Wiśniewska-Kowalczyk";

/** Numery, daty i kwoty złamane w środku: takiej liczby nie da się przeczytać jednym rzutem oka. */
function brokenNumbers(page: Page) {
  return page.evaluate(() => {
    const found: string[] = [];
    const texts = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    for (let node = texts.nextNode(); node; node = texts.nextNode()) {
      for (const match of (node.textContent ?? "").matchAll(/[\d/.,\u00a0]{5,}(zł)?/g)) {
        const range = document.createRange();
        range.setStart(node, match.index);
        range.setEnd(node, match.index + match[0].length);
        const lines = new Set([...range.getClientRects()].map((box) => Math.round(box.top)));
        if (lines.size > 1) found.push(match[0]);
      }
    }
    return found;
  });
}

/** Elementy, których treść wychodzi poza kartę albo kartę wypycha za ekran. */
function overflowing(page: Page) {
  return page.evaluate(() => {
    const tolerance = 1;
    const found: string[] = [];
    for (const card of document.querySelectorAll("main section")) {
      const edge = card.getBoundingClientRect();
      if (edge.right > window.innerWidth + tolerance) found.push(`karta: ${card.textContent}`);
      for (const element of card.querySelectorAll("*")) {
        const box = element.getBoundingClientRect();
        const isHidden = box.width <= 1 || element.closest(".sr-only") !== null;
        const isOutside = box.right > edge.right + tolerance || box.left < edge.left - tolerance;
        const isCut =
          element.scrollWidth > element.clientWidth + tolerance &&
          getComputedStyle(element).display !== "inline" &&
          element.tagName !== "INPUT";
        if (!isHidden && (isOutside || isCut)) found.push(element.outerHTML.slice(0, 160));
      }
    }
    if (document.documentElement.scrollWidth > window.innerWidth) found.push("cała strona");
    return found;
  });
}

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
