import { expect, test } from "@playwright/test";

import { problemsOn } from "./support/accessibility";
import { brokenNumbers, overflowing } from "./support/layout";
import { note, priced, sentOffer } from "./support/offer";
import { logIn, personWithPhone } from "./support/person";

test("klient czyta ofertę z linku bez logowania, a link nigdzie nie wycieka", async ({
  page,
  playwright,
  baseURL,
}) => {
  const team = await playwright.request.newContext(baseURL ? { baseURL } : {});
  await logIn(team, await personWithPhone({ role: "OWNER" }));
  const address = await sentOffer(team, {
    content: {
      intro: "Dzień dobry, tak jak rozmawialiśmy.",
      variants: [
        {
          name: "",
          lines: [
            priced("Kamera ćwiczebna ".repeat(4).trim(), "123456.70", { quantity: "2.5" }),
            note("Montaż ustalimy osobno"),
          ],
        },
      ],
    },
  });
  await team.dispose();

  const asked: string[] = [];
  const named: string[] = [];
  page.on("request", (request) => {
    if (request.url().includes("/api/")) asked.push(request.url());
    if ((request.headers().referer ?? "").includes("/oferta/")) named.push(request.url());
  });
  const blocked: string[] = [];
  page.on("console", (message) => {
    if (message.text().includes("Content Security Policy")) blocked.push(message.text());
  });
  const answer = await page.goto(address);

  await expect(page.getByRole("heading", { level: 1, name: /^Oferta BIZ/ })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Razem z VAT" })).toBeVisible();
  await expect(page.getByRole("link", { name: /^Zadzwoń/ })).toBeVisible();
  for (const width of [390, 760, 1240, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    expect(await overflowing(page), `szerokość ${String(width)}`).toEqual([]);
    expect(await brokenNumbers(page), `szerokość ${String(width)}`).toEqual([]);
    expect(await problemsOn(page), `szerokość ${String(width)}`).toEqual([]);
  }
  expect([asked, named, blocked]).toEqual([[], [], []]);
  const headers = answer?.headers() ?? {};
  expect(headers["referrer-policy"]).toBe("no-referrer");
  expect(headers["x-robots-tag"]).toBe("noindex, nofollow");
  expect(headers["cache-control"]).toContain("no-store");
});

test("zły link mówi, co zrobić, i nie prowadzi do logowania", async ({ page }) => {
  await page.goto(`/oferta/${"a".repeat(43)}`);

  await expect(page.getByRole("heading", { name: "Nie ma takiej oferty" }).last()).toBeVisible();
  await expect(page.getByRole("link", { name: /^Zadzwoń/ })).toBeVisible();
  expect(await problemsOn(page)).toEqual([]);
});
