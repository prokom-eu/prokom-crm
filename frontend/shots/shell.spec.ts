import { expect, test } from "@playwright/test";

import { withFullMenu } from "../e2e/support/menu";
import { logIn, personWithPhone } from "../e2e/support/person";
import { shoot } from "./shoot";

test.beforeEach(async ({ page }) => {
  await logIn(page.request, await personWithPhone());
});

test("rama z pełnym menu", async ({ page }) => {
  await withFullMenu(page);
  await page.goto("/wiecej");
  await expect(page.getByRole("main").getByRole("link", { name: "Oferty" })).toBeVisible();
  await shoot(page, "wiecej", { fullPage: false });

  await page.keyboard.press("Control+k");
  await page.keyboard.type("o");
  await expect(page.getByRole("listbox")).toBeVisible();
  await shoot(page, "pasek", { fullPage: false });
});

// Zmyślone wyniki: w prawdziwej bazie e2e są ślady wielu przebiegów.
const HITS = [
  {
    kind: "customer",
    id: "k1",
    title: "Pensjonat Zmyślony",
    detail: "Anna Zmyślona, Rabka-Zdrój",
  },
  { kind: "customer", id: "k2", title: "Pensjonat Próbny", detail: "Nowy Targ" },
  { kind: "case", id: "c1", title: "Kamery na parking pensjonatu", detail: "S/2027/00001" },
  { kind: "draft", id: "d1", title: "Pan z pensjonatu pyta o rolki", detail: "Paweł Próbny" },
];

test("szukanie w pasku", async ({ page }) => {
  await withFullMenu(page);
  await page.route("**/api/v1/search", (route) => route.fulfill({ json: { hits: HITS } }));
  await page.goto("/wiecej");
  await page.keyboard.press("Control+k");
  await page.keyboard.type("pensjo");
  await expect(page.getByRole("option", { name: /Pensjonat Zmyślony/ })).toBeVisible();
  await shoot(page, "pasek-szukaj", { fullPage: false });
});

test("stany", async ({ page, context }) => {
  await page.route("**/api/v1/menu", (route) => route.fulfill({ json: { areas: [] } }));
  await page.goto("/");
  await expect(page.getByText("Twoje miejsce jest gotowe")).toBeVisible();
  await shoot(page, "start-pusty", { fullPage: false });

  await page.goto("/nie-ma-mnie");
  await context.setOffline(true);
  await expect(page.getByText(/Nie ma internetu/)).toBeVisible();
  await shoot(page, "brak-ekranu-i-sieci", { fullPage: false });
  await context.setOffline(false);

  await page.getByRole("button", { name: "Uwaga" }).click();
  await shoot(page, "uwaga", { fullPage: false });
});

test("Strefa", async ({ page }) => {
  await page.goto("/strefa");
  await shoot(page, "strefa", { fullPage: false });
});
