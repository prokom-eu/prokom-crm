import { expect, type Response, test } from "@playwright/test";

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
  const named: Promise<string>[] = [];
  page.on("request", (request) => {
    if (request.url().includes("/api/")) asked.push(request.url());
    named.push(
      request
        .allHeaders()
        .then(({ referer = "" }) => (referer.includes("/oferta/") ? referer : "")),
    );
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
    await page.emulateMedia({ colorScheme: width === 760 || width === 1240 ? "dark" : "light" });
    await page.setViewportSize({ width, height: 900 });
    expect(await overflowing(page), `szerokość ${String(width)}`).toEqual([]);
    expect(await brokenNumbers(page), `szerokość ${String(width)}`).toEqual([]);
    expect(await problemsOn(page), `szerokość ${String(width)}`).toEqual([]);
  }
  expect([asked, blocked]).toEqual([[], []]);
  expect(named.length).toBeGreaterThan(1);
  expect((await Promise.all(named)).filter(Boolean)).toEqual([]);
  staysPrivate(answer);
});

test("suma, której oferta nie pokazuje, nie jest nawet w kodzie strony", async ({
  page,
  playwright,
  baseURL,
}) => {
  const team = await playwright.request.newContext(baseURL ? { baseURL } : {});
  await logIn(team, await personWithPhone({ role: "OWNER" }));
  const lines = [priced("Kamera", "1000.00"), priced("Rejestrator", "111.00")];
  const address = await sentOffer(team, {
    content: { blocks: ["CUSTOMER", "CONTACT"], variants: [{ name: "", lines }] },
  });
  await team.dispose();

  const code = (await (await page.goto(address))?.text()) ?? "";

  expect(code).toContain("Rejestrator");
  // Netto i brutto: 1111,00 i 1366,53.
  expect(code).not.toMatch(/1\s?111[.,]00|1\s?366[.,]53/);
});

const TOKEN = "a".repeat(43);

for (const address of ["/oferta", `/oferta/${TOKEN}`, `/oferta/${TOKEN}/x`, `/Oferta/${TOKEN}`]) {
  test(`zły link ${address} mówi, co zrobić, i nie prowadzi do logowania`, async ({ page }) => {
    const answer = await page.goto(address);

    await expect(page.getByRole("heading", { level: 1 })).toHaveText("Nie ma takiej oferty");
    await expect(page.getByRole("link", { name: /^Zadzwoń/ })).toBeVisible();
    expect(new URL(page.url()).pathname).toBe(address.replace("Oferta", "oferta"));
    staysPrivate(answer);
    expect(await problemsOn(page)).toEqual([]);
  });
}

function staysPrivate(answer: Response | null) {
  const headers = answer?.headers() ?? {};
  expect(headers["referrer-policy"]).toBe("no-referrer");
  expect(headers["x-robots-tag"]).toBe("noindex, nofollow");
  expect(headers["cache-control"]).toContain("no-store");
}
