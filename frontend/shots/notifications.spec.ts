import { expect, test } from "@playwright/test";

import { withMessages } from "../e2e/support/inbox";
import { withFullMenu } from "../e2e/support/menu";
import { logIn, personWithPhone } from "../e2e/support/person";
import { shoot } from "./shoot";

test("powiadomienia", async ({ page }) => {
  await logIn(page.request, await personWithPhone());
  await withFullMenu(page);
  await withMessages(page);
  await page.goto("/");
  const bell = page.getByRole("button", { name: /^Powiadomienia/ });
  await expect(bell).toContainText("12");
  await shoot(page, "powiadomienia-licznik", { fullPage: false });

  await bell.click();
  await expect(page.getByRole("dialog").getByRole("listitem")).toHaveCount(3);
  await shoot(page, "powiadomienia", { fullPage: false });
});
