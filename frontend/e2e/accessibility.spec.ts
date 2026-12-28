import AxeBuilder from "@axe-core/playwright";
import { expect, type Page, test } from "@playwright/test";

import { logIn, personWithPhone } from "./support/person";

async function problemsOn(page: Page): Promise<string[]> {
  const { violations } = await new AxeBuilder({ page }).analyze();
  return violations.flatMap(({ id, nodes }) => nodes.map(({ html }) => `${id}: ${html}`));
}

for (const colorScheme of ["light", "dark"] as const) {
  test(`logowanie i konto nie mają błędów dostępności: ${colorScheme}`, async ({ page }) => {
    await page.emulateMedia({ colorScheme, reducedMotion: "reduce" });
    await page.goto("/logowanie?powod=koniec-sesji");
    expect(await problemsOn(page)).toEqual([]);

    const person = await personWithPhone();
    await page.getByLabel("E-mail firmowy").fill(person.email);
    await page.getByLabel("Hasło", { exact: true }).fill(person.password);
    await page.getByRole("button", { name: "Dalej" }).click();
    await expect(page.getByLabel("Sześć cyfr z telefonu")).toBeFocused();
    expect(await problemsOn(page)).toEqual([]);

    await logIn(page.request, person);
    await page.goto("/konto");
    await expect(page.getByText(person.email)).toBeVisible();
    expect(await problemsOn(page)).toEqual([]);
  });
}
