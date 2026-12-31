import { expect, type Locator } from "@playwright/test";

/** Przycisk „Dokończ” na karcie szkicu, gotowy do użycia. */
export async function finishOf(draft: Locator): Promise<Locator> {
  const button = draft.getByRole("button", { name: "Dokończ" });
  // why: dopóki nie wczytają się linie spraw, przycisk jest zajęty i nie przyjmuje kliknięcia.
  await expect(button).toBeVisible();
  await expect(button).not.toHaveAttribute("aria-busy");
  return button;
}
