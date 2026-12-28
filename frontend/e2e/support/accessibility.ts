import AxeBuilder from "@axe-core/playwright";
import type { Page } from "@playwright/test";

const SMALLEST = 44;

/** Błędy testu axe i cele dotyku mniejsze niż 44 px (docs/17-wyglad.md §2), których axe nie mierzy. */
export async function problemsOn(page: Page): Promise<string[]> {
  const { violations } = await new AxeBuilder({ page }).analyze();
  const small = await page
    .locator("button, a, input, textarea, [role=radio], [role=option]")
    .evaluateAll(
      (elements, smallest) =>
        elements
          .filter((element) => element.checkVisibility({ visibilityProperty: true }))
          .map((element) => ({ element, size: element.getBoundingClientRect() }))
          // Połówki piksela to zaokrąglenie przeglądarki.
          .filter(({ size }) => Math.min(size.width, size.height) < smallest - 0.5)
          .map(({ element }) => element.outerHTML),
      SMALLEST,
    );
  return [
    ...violations.flatMap(({ id, nodes }) => nodes.map(({ html }) => `${id}: ${html}`)),
    ...small.map((html) => `mniej niż 44 px: ${html}`),
  ];
}
