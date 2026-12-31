import { randomUUID } from "node:crypto";

import { expect, test } from "@playwright/test";

import { problemsOn } from "./support/accessibility";
import { finishOf } from "./support/draft";
import { brokenNumbers, overflowing } from "./support/layout";
import { logIn, personWithPhone } from "./support/person";

test.use({ hasTouch: true, viewport: { width: 390, height: 844 } });

/** Ścieżka 2 z docs/11 §5, od początku do końca na telefonie. */
test("zapis bez zasięgu staje się sprawą, a sprawa jest na ekranie Dziś", async ({
  page,
  context,
}) => {
  // Handlowiec bez włączonej linii nie zakłada spraw, a właściciel ma wszystkie.
  await logIn(page.request, await personWithPhone({ role: "OWNER" }));
  const text = `Szlaban nie wpuszcza gości ${randomUUID().slice(0, 8)}`;
  const draft = page
    .getByRole("list", { name: "Do uzupełnienia" })
    .getByRole("listitem")
    .filter({ hasText: text });
  await page.goto("/szybko");
  await page.getByRole("button", { name: "Szybki zapis" }).waitFor();

  await context.setOffline(true);
  await page.getByRole("button", { name: "Szybki zapis" }).tap();
  await page.getByLabel("Kto i czego potrzebuje").fill(text);
  await page.getByRole("button", { name: "Zapisz" }).tap();
  await expect(page.getByText("Zapisy, które czekają na wysłanie: 1")).toBeVisible();
  await expect(draft).toBeHidden();

  await context.setOffline(false);
  await expect(draft).toBeVisible();
  await expect(page.getByText(/czekają na wysłanie/)).toBeHidden();

  await (await finishOf(draft)).tap();
  const dialog = page.getByRole("dialog");
  await dialog.getByRole("radio", { name: "Instalacje", exact: true }).tap();
  await dialog.getByRole("radio", { name: "Uzupełnię później" }).tap();
  await dialog.getByRole("button", { name: "Dokończ" }).tap();
  await expect(page.getByRole("heading", { level: 1, name: text })).toBeVisible();

  await page.goto("/dzis");
  const item = page
    .getByRole("list", { name: "Kolejka" })
    .getByRole("listitem")
    .filter({ hasText: text });
  await expect(item).toBeVisible();
  expect(await problemsOn(page)).toEqual([]);
  expect(await overflowing(page)).toEqual([]);
  expect(await brokenNumbers(page)).toEqual([]);
  await item.getByRole("button", { name: `Biorę: ${text}` }).tap();
  await expect(
    item.getByRole("button", { name: `Klient dostał odpowiedź: ${text}` }),
  ).toBeVisible();
});
