import { test } from "@playwright/test";

import { logIn, newPerson } from "../e2e/support/person";
import { shoot } from "./shoot";

test("wygląd", async ({ page, context }) => {
  await logIn(context, await newPerson());
  await page.goto("/wyglad");
  await shoot(page, "wyglad");
});
