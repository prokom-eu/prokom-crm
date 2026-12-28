import { expect, test } from "@playwright/test";

import { logIn, newPerson, personWithPhone } from "../e2e/support/person";
import { shoot } from "./shoot";

test("logowanie", async ({ page }) => {
  await page.goto("/logowanie");
  await shoot(page, "logowanie");
});

test("drugi krok i konto", async ({ page }) => {
  const person = await personWithPhone();
  await page.goto("/logowanie");
  await page.getByLabel("E-mail firmowy").fill(person.email);
  await page.getByLabel("Hasło", { exact: true }).fill(person.password);
  await page.getByRole("button", { name: "Dalej" }).click();
  await expect(page.getByLabel("Sześć cyfr z telefonu")).toBeFocused();
  await shoot(page, "logowanie-kod");

  await logIn(page.request, person);
  await page.goto("/konto");
  await expect(page.getByText(person.email)).toBeVisible();
  await shoot(page, "konto");
});

test("pierwsze logowanie", async ({ page }) => {
  const person = await newPerson();
  await page.goto("/logowanie");
  await page.getByLabel("E-mail firmowy").fill(person.email);
  await page.getByLabel("Hasło", { exact: true }).fill(person.password);
  await page.getByRole("button", { name: "Dalej" }).click();
  await expect(page.getByRole("img", { name: /Kod QR/ })).toBeVisible();
  await shoot(page, "logowanie-pierwsze");
});
