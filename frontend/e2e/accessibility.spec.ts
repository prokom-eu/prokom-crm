import { expect, test } from "@playwright/test";

import { problemsOn } from "./support/accessibility";
import {
  givePasswordOn,
  logIn,
  newPerson,
  personWithPhone,
  refuseUntilConfirmed,
} from "./support/person";
import { previousCode } from "./support/totp";

for (const colorScheme of ["light", "dark"] as const) {
  test.describe(`dostępność, tryb ${colorScheme}`, () => {
    test.beforeEach(async ({ page }) => {
      await page.emulateMedia({ colorScheme, reducedMotion: "reduce" });
    });

    test("logowanie i konto", async ({ page }) => {
      await page.goto("/logowanie?powod=koniec-sesji");
      expect(await problemsOn(page)).toEqual([]);

      const person = await personWithPhone();
      await givePasswordOn(page, person);
      await expect(page.getByLabel("Sześć cyfr z telefonu")).toBeFocused();
      expect(await problemsOn(page)).toEqual([]);
      await page.getByRole("button", { name: /mam kod zapasowy/ }).click();
      await expect(page.getByLabel("Kod zapasowy")).toBeFocused();
      expect(await problemsOn(page)).toEqual([]);

      await logIn(page.request, person);
      await refuseUntilConfirmed(page, "recovery-codes");
      await page.goto("/konto");
      await expect(page.getByText(person.email)).toBeVisible();
      expect(await problemsOn(page)).toEqual([]);
      await page.getByRole("button", { name: "Wydaj nowe kody" }).click();
      await expect(page.getByRole("dialog", { name: "Potwierdź, że to Ty" })).toBeVisible();
      expect(await problemsOn(page)).toEqual([]);
    });

    test("pierwsze logowanie", async ({ page }) => {
      const person = await newPerson();
      await page.goto("/logowanie");
      await givePasswordOn(page, person);
      await expect(page.getByRole("img", { name: /Kod QR/ })).toBeVisible();
      expect(await problemsOn(page)).toEqual([]);

      const key = page.getByText(/^([A-Z2-7]{4} )+[A-Z2-7]{1,4}$/);
      const secret = ((await key.textContent()) ?? "").replaceAll(" ", "");
      await page.getByLabel("Sześć cyfr z telefonu").fill(await previousCode(secret));
      await page.getByRole("button", { name: "Włącz telefon" }).click();
      await expect(page.getByRole("list", { name: "Kody zapasowe" })).toBeVisible();
      expect(await problemsOn(page)).toEqual([]);
    });
  });
}
