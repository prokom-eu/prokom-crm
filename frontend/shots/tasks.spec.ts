import { expect, test } from "@playwright/test";

import { addCase, inDays } from "../e2e/support/case";
import { logIn, personWithPhone } from "../e2e/support/person";
import { shoot } from "./shoot";

test("moja lista zadań", async ({ page }) => {
  test.slow();
  const name = `Olga ${String(Date.now()).slice(-6)}`;
  await logIn(page.request, await personWithPhone({ role: "OWNER", name }));
  const dialog = page.getByRole("dialog");
  const addTask = async (button: string, what: string, until: string) => {
    await page.getByRole("button", { name: button }).click();
    await dialog.getByLabel("Co zrobić").fill(what);
    await dialog.getByLabel("Do kiedy").fill(until);
    await expect(dialog.getByRole("radio", { name })).toBeChecked();
    await dialog.getByRole("button", { name: "Dodaj", exact: true }).click();
    await expect(dialog).toBeHidden();
  };
  await page.goto("/sprawy");
  await addCase(page, `Alarm w pracowni ${name}`);
  await page.getByRole("link", { name: `Alarm w pracowni ${name}` }).click();
  await addTask("Dodaj zadanie", "Zamów czujki", inDays(0, "23:30"));
  await addTask("Dodaj zadanie", "Umów montaż", inDays(6, "12:00"));
  await page.goto("/zadania");
  await addTask("Nowe zadanie", "Zamów papier do kas", inDays(0, "23:45"));
  await addTask("Nowe zadanie", "Przejrzyj narzędzia w magazynie", inDays(2));
  await expect(page.getByText(/^Zadanie dodane/)).toBeHidden({ timeout: 15_000 });
  await shoot(page, "zadania");
  await page.getByRole("button", { name: "Nowe zadanie" }).click();
  await expect(dialog.getByRole("radio", { name })).toBeVisible();
  await shoot(page, "zadania-nowe", { fullPage: false });
});
