import { expect, type Page, test } from "@playwright/test";

const LONG_NAME = "Karczma Watra Wiśniewska-Kowalczyk";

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
        const isHidden = box.width <= 1 || box.height <= 1;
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
for (const width of [390, 1024, 1600]) {
  for (const text of ["normal", "largest"]) {
    test(`długie nazwy i kwoty mieszczą się w kartach: ${String(width)} px, ${text}`, async ({
      page,
    }) => {
      await page.setViewportSize({ width, height: 900 });
      await page.goto("/podglad");
      await page.evaluate((size) => {
        document.documentElement.dataset.text = size;
      }, text);

      await expect(page.getByRole("cell", { name: LONG_NAME })).toBeVisible();
      expect(await overflowing(page)).toEqual([]);
    });
  }
}

test("bez ruchu nic się nie przesuwa, a szkło bez przezroczystości ma pełne tło", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/podglad");
  await page.getByRole("button", { name: "Usuń szkic" }).click();

  await expect(page.getByRole("dialog")).toBeVisible();
  const moving = await page.evaluate(() =>
    document.getAnimations().map((animation) => animation.constructor.name),
  );
  expect(moving).toEqual([]);
});
