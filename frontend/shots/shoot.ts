import { join } from "node:path";

import type { Page } from "@playwright/test";

const WIDTHS = [
  { width: 1440, height: 900 },
  { width: 390, height: 844 },
];
const MODES = ["light", "dark"] as const;

/** Zapisuje ekran w obu szerokościach i obu trybach do `test-results/zrzuty/`. */
export async function shoot(page: Page, name: string, { fullPage = true } = {}) {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.evaluate(() => document.fonts.ready);
  for (const size of WIDTHS) {
    await page.setViewportSize(size);
    for (const colorScheme of MODES) {
      await page.emulateMedia({ colorScheme });
      // why: przy zmianie trybu kolory przechodzą płynnie, a zrzut ma pokazać stan końcowy.
      await page.evaluate(() =>
        Promise.allSettled(
          document
            .getAnimations()
            .filter((animation) => animation instanceof CSSTransition)
            .map((animation) => animation.finished),
        ),
      );
      const file = `${name}-${String(size.width)}-${colorScheme}.png`;
      await page.screenshot({ path: join("test-results", "zrzuty", file), fullPage });
    }
  }
}
