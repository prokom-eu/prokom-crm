import { expect, test } from "@playwright/test";

import { problemsOn } from "./support/accessibility";
import { addCase, inDays } from "./support/case";
import { brokenNumbers, overflowing } from "./support/layout";
import { logIn, personWithPhone } from "./support/person";

test("zadanie z listy: dodane, przełożone i zrobione, a zadanie ze sprawy prowadzi do niej", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  const [first, name] = ["Zamów papier do kas", `Paulina Próbna ${String(Date.now())}`];
  await logIn(page.request, await personWithPhone({ role: "OWNER", name }));
  await page.goto("/zadania");
  await expect(page.getByText("Nic nie czeka na zrobienie.")).toBeVisible();

  const dialog = page.getByRole("dialog");
  const save = async (button: string) => {
    await dialog.getByRole("button", { name: button, exact: true }).click();
    await expect(dialog).toBeHidden();
  };
  const later = page.getByRole("list", { name: "Później" });
  await page.getByRole("button", { name: "Nowe zadanie" }).click();
  await dialog.getByLabel("Co zrobić").fill(first);
  await dialog.getByLabel("Do kiedy").fill(inDays(3));
  await expect(dialog.getByRole("radio", { name })).toBeChecked();
  await save("Dodaj");
  await expect(later.getByText(first)).toBeVisible();

  await page.getByRole("button", { name: `Popraw: ${first}` }).click();
  await dialog.getByLabel("Co zrobić").fill(`${first} i etykiety`);
  await dialog.getByLabel("Do kiedy").fill(inDays(5, "12:30"));
  await save("Zapisz");
  await expect(later.getByText(/12:30/)).toBeVisible();
  await page.getByRole("button", { name: `Zrobione: ${first} i etykiety` }).click();
  await expect(page.getByText(`${first} i etykiety`)).toBeHidden();
  await expect(page.getByText("Nic nie czeka na zrobienie.")).toBeVisible();

  await page.goto("/sprawy");
  const title = `Alarm ${name}`;
  await addCase(page, title);
  await page.getByRole("link", { name: title }).click();
  await page.getByRole("button", { name: "Dodaj zadanie" }).click();
  await dialog.getByLabel("Co zrobić").fill("Zamów czujki");
  await dialog.getByLabel("Do kiedy").fill(inDays(4));
  await expect(dialog.getByRole("radio", { name })).toBeChecked();
  await save("Dodaj");
  await page.goto("/zadania");
  await expect(later.getByRole("link", { name: title })).toBeVisible();
  expect(await problemsOn(page)).toEqual([]);
  for (const width of [390, 1000, 1200, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    expect(await overflowing(page)).toEqual([]);
    expect(await brokenNumbers(page)).toEqual([]);
  }
  await later.getByRole("link", { name: title }).click();
  await expect(page.getByRole("heading", { name: title, level: 1 })).toBeVisible();
});
