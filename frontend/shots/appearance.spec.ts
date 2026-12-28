import { test } from "@playwright/test";

import { logIn, personWithPhone } from "../e2e/support/person";
import { shoot } from "./shoot";

test("wygląd", async ({ page, context }) => {
  await logIn(context.request, await personWithPhone());
  await page.goto("/wyglad");
  await shoot(page, "wyglad");
});
