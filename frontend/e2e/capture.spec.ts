import { expect, type Page, test } from "@playwright/test";

import { problemsOn } from "./support/accessibility";
import { brokenNumbers, overflowing } from "./support/layout";
import { logIn, personWithPhone } from "./support/person";

const TEXT = "Kto i czego potrzebuje";
const list = (page: Page) => page.getByRole("list", { name: "Do uzupełnienia" });
const waiting = (page: Page) => page.getByRole("list", { name: "Czeka na wysłanie" });
/** Najmniejszy obrazek, którego początek zgadza się z rozszerzeniem. */
const photo = (name: string) => ({
  name,
  mimeType: "image/jpeg",
  buffer: Buffer.concat([Buffer.from([0xff, 0xd8, 0xff, 0xe0]), Buffer.alloc(64, 1)]),
});

/** Zapytania, które coś zapisują, bez tych, które padły przed serwerem. */
function savesOn(page: Page) {
  const saves: string[] = [];
  page.on("requestfinished", (request) => {
    if (request.method() === "POST") saves.push(new URL(request.url()).pathname);
  });
  return saves;
}

test.use({ hasTouch: true, viewport: { width: 390, height: 844 } });

test.beforeEach(async ({ page }) => {
  await logIn(page.request, await personWithPhone());
});

test("KA 1 i 4: trzy dotknięcia do zapisanego szkicu, a zdjęcie jest przy nim", async ({
  page,
}) => {
  await page.goto("/sprawy");
  await page.getByRole("button", { name: "Szybki zapis" }).tap();
  await expect(page.getByLabel(TEXT)).toBeFocused();
  await page.keyboard.type("Pan z pensjonatu chce kamery, 600 000 000");
  await page.getByLabel("Zrób zdjęcie").first().setInputFiles(photo("image.jpg"));
  expect(await problemsOn(page)).toEqual([]);
  await page.getByRole("button", { name: "Zapisz" }).tap();
  await expect(page.getByText(/^Zapisane\. Dokończysz/).first()).toBeVisible();

  await page.goto("/szybko");
  await expect(list(page).getByText("Pan z pensjonatu chce kamery, 600 000 000")).toBeVisible();
  const file = list(page).getByRole("link", { name: "image.jpg" });
  const answer = await page.request.get((await file.getAttribute("href")) ?? "");
  expect(answer.status()).toBe(200);
  expect(await problemsOn(page)).toEqual([]);
  for (const width of [390, 1000, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    expect(await overflowing(page)).toEqual([]);
    expect(await brokenNumbers(page)).toEqual([]);
  }
});

test("KA 2 i 3: bez sieci zapis czeka, przetrwa zamknięcie karty i wysyła się raz", async ({
  page,
  context,
}) => {
  await page.goto("/sprawy");
  await page.getByRole("button", { name: "Szybki zapis" }).waitFor();
  await context.setOffline(true);
  await page.getByRole("button", { name: "Szybki zapis" }).tap();
  await page.getByLabel(TEXT).fill("Hotel pyta o drugi rejestrator");
  await page.getByLabel("Zrób zdjęcie").first().setInputFiles(photo("tablica.jpg"));
  await page.getByRole("button", { name: "Zapisz" }).tap();
  await expect(page.getByText(/^Zapisane na tym urządzeniu/).first()).toBeVisible();
  await expect(page.getByText("Zapisy, które czekają na wysłanie: 1")).toBeVisible();
  await page.close();

  await context.setOffline(false);
  const later = await context.newPage();
  const saves = savesOn(later);
  await later.goto("/szybko");

  await expect(list(later).getByText("Hotel pyta o drugi rejestrator")).toBeVisible();
  await expect(list(later).getByRole("link", { name: "tablica.jpg" })).toBeVisible();
  await expect(waiting(later)).toBeHidden();
  await later.reload();
  await expect(list(later).getByRole("listitem").filter({ hasText: "Hotel pyta" })).toHaveCount(1);
  expect(saves).toEqual(["/api/v1/drafts", "/api/v1/files"]);
});

test("następna osoba na tym komputerze nie widzi cudzego zapisu i go nie wysyła", async ({
  page,
  context,
}) => {
  await page.goto("/szybko");
  await page.getByRole("button", { name: "Szybki zapis" }).waitFor();
  await context.setOffline(true);
  await page.getByRole("button", { name: "Szybki zapis" }).tap();
  await page.getByLabel(TEXT).fill("Zapis poprzedniej osoby");
  await page.getByRole("button", { name: "Zapisz" }).tap();
  await expect(waiting(page).getByText("Zapis poprzedniej osoby")).toBeVisible();
  await page.close();

  await context.clearCookies();
  await context.setOffline(false);
  const next = await context.newPage();
  await logIn(next.request, await personWithPhone());
  const saves = savesOn(next);
  await next.goto("/szybko");
  await expect(next.getByText("Nic nie czeka na dokończenie.")).toBeVisible();
  await expect(next.getByText("Zapis poprzedniej osoby")).toBeHidden();
  expect(saves).toEqual([]);
});

test("powrót sieci wysyła zapis bez żadnego dotknięcia", async ({ page, context }) => {
  await page.goto("/szybko");
  await page.getByRole("button", { name: "Szybki zapis" }).waitFor();
  await context.setOffline(true);
  await page.getByRole("button", { name: "Szybki zapis" }).tap();
  await page.getByLabel("Numer telefonu").fill("600 000 000");
  await page.getByRole("button", { name: "Zapisz" }).tap();
  await expect(waiting(page).getByText("600 000 000")).toBeVisible();

  await context.setOffline(false);

  await expect(list(page).getByText("600 000 000").first()).toBeVisible();
  await expect(waiting(page)).toBeHidden();
});
