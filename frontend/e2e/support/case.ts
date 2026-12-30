import { expect, type Page } from "@playwright/test";

/** Dodaje sprawę z ekranu spraw i, jeśli trzeba, od razu ją bierze. */
export async function addCase(
  page: Page,
  title: string,
  { line = "Biznes", customer = "", isTaken = true } = {},
) {
  await page.getByRole("button", { name: "Nowa sprawa" }).click();
  const dialog = page.getByRole("dialog");
  await dialog.getByLabel("O co chodzi").fill(title);
  await dialog.getByRole("radio", { name: line, exact: true }).click();
  if (customer) {
    await dialog.getByLabel("Klient").fill(customer);
    await dialog.getByRole("button", { name: customer }).first().click();
  }
  await dialog.getByRole("button", { name: "Dodaj sprawę" }).click();
  await expect(dialog).toBeHidden();
  if (isTaken) await page.getByRole("button", { name: `Biorę: ${title}` }).click();
}

/** Termin za kilka dni, w zapisie pola z datą i godziną. */
export const inDays = (days: number, time = "10:00") =>
  `${new Date(Date.now() + days * 86_400_000).toISOString().slice(0, 10)}T${time}`;
