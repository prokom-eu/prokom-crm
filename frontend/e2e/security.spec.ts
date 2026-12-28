import { expect, test } from "@playwright/test";

import { logIn, personWithPhone, refuseUntilConfirmed } from "./support/person";

declare global {
  interface Window {
    wasAttacked?: boolean;
  }
}

test("skrypt wpisany w nazwę jest tylko tekstem, a obcy skrypt się nie wykona", async ({
  page,
}) => {
  const violations: string[] = [];
  page.on("console", (message) => {
    if (message.text().includes("Content Security Policy")) violations.push(message.text());
  });
  const name = "<script>wasAttacked=true</script><img src=x onerror=wasAttacked=true>";
  await logIn(page.request, await personWithPhone({ name }));

  await refuseUntilConfirmed(page, "recovery-codes");
  const response = await page.goto("/konto");
  await expect(page.getByText(name)).toBeVisible();
  // Okno Radix dokłada własny styl; przy właściwej polityce nic nie zgłasza.
  await page.getByRole("button", { name: "Wydaj nowe kody" }).click();
  await expect(page.getByRole("dialog")).toBeVisible();
  expect(violations).toEqual([]);

  const policy = response?.headers()["content-security-policy"] ?? "";
  expect(policy).toMatch(/script-src 'self' 'nonce-[^']+';/);
  await page.evaluate(() => {
    document.body.insertAdjacentHTML("beforeend", "<img src=x onerror='wasAttacked=true'>");
    const script = document.createElement("script");
    script.textContent = "wasAttacked=true";
    document.body.append(script);
  });
  await expect.poll(() => violations.length).toBeGreaterThanOrEqual(2);
  expect(await page.evaluate(() => window.wasAttacked)).toBeUndefined();
});

test("sesja nie zostawia śladu, który może odczytać skrypt", async ({ page, context }) => {
  await logIn(context.request, await personWithPhone());
  await page.goto("/konto");
  await expect(page.getByRole("heading", { name: "Moje konto" })).toBeVisible();

  const visible = await page.evaluate(() => ({
    stored: localStorage.length + sessionStorage.length,
    cookies: document.cookie,
  }));

  expect(visible.stored).toBe(0);
  expect(visible.cookies).not.toContain("sessionid");
});
