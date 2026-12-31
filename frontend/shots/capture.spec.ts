import { expect, test } from "@playwright/test";

import { logIn, personWithPhone } from "../e2e/support/person";
import { shoot } from "./shoot";

test("Szybki zapis i lista do uzupełnienia", async ({ page, context }) => {
  test.slow();
  await logIn(page.request, await personWithPhone({ role: "OWNER", name: "Olga Próbna" }));
  await page.goto("/szybko");
  const open = page.getByRole("button", { name: "Szybki zapis" });
  const save = async (text: string, waits = false) => {
    await open.click();
    await page.getByLabel("Kto i czego potrzebuje").fill(text);
    if (waits) await page.getByLabel("Klient czeka dziś").click();
    await page.getByRole("button", { name: "Zapisz" }).click();
    await expect(
      page.getByRole("list", { name: "Do uzupełnienia" }).getByText(text).first(),
    ).toBeVisible();
  };
  await save("Pani z pensjonatu pyta o drugą kasę na taras, od maja. 600 000 000", true);
  await save("Kamery na parking, oddzwonić po 15");
  await save("601 000 000");
  await expect(page.getByText(/^Zapisane\. Dokończysz/)).toBeHidden({ timeout: 15_000 });
  await shoot(page, "szybko-lista");
  await page.getByRole("button", { name: "Dokończ" }).first().click();
  await page.getByRole("radio", { name: "Biznes", exact: true }).click();
  await page.getByRole("radio", { name: "Nowy klient" }).click();
  await shoot(page, "szybko-dokoncz", { fullPage: false });
  await page.keyboard.press("Escape");
  await open.click();
  await page
    .getByLabel("Kto i czego potrzebuje")
    .fill("Pan z biura rachunkowego: drukarka gubi papier");
  await page.getByLabel("Numer telefonu").fill("600 000 000");
  await shoot(page, "szybko-okno", { fullPage: false });
  await context.setOffline(true);
  await page.getByRole("button", { name: "Zapisz" }).click();
  await expect(page.getByText("Zapisy, które czekają na wysłanie: 1")).toBeVisible();
  await expect(page.getByText(/^Zapisane na tym/)).toBeHidden({ timeout: 15_000 });
  await shoot(page, "szybko-bez-sieci");
});
