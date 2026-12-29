import { expect, test } from "@playwright/test";

import { logIn, personWithPhone } from "../e2e/support/person";
import { shoot } from "./shoot";

/** Cennik z `make seed`. */
test("cennik usług", async ({ page }) => {
  await logIn(page.request, await personWithPhone({ role: "OWNER" }));
  await page.goto("/cennik");
  await expect(page.getByRole("row", { name: /Dojazd do klienta/ })).toBeVisible();
  await shoot(page, "cennik");

  await page.getByRole("button", { name: "Nowa stawka: Dojazd do klienta" }).click();
  await shoot(page, "cennik-stawka", { fullPage: false });
});
