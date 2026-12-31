import { expect, test } from "@playwright/test";

import { logIn, personWithPhone } from "./support/person";

interface Manifest {
  start_url: string;
  display: string;
  icons: { src: string }[];
}

test("panel da się dodać do ekranu telefonu, a Strefa klienta nie", async ({ page }) => {
  await page.goto("/logowanie");
  const address = await page.locator("link[rel=manifest]").getAttribute("href");
  const answer = await page.request.get(address ?? "");
  expect(answer.headers()["content-type"]).toContain("application/manifest+json");
  const manifest = (await answer.json()) as Manifest;
  expect(manifest).toMatchObject({ start_url: "/", display: "standalone" });
  // Skrót dostałaby też osoba bez prawa do ekranu.
  expect(manifest).not.toHaveProperty("shortcuts");
  const apple = await page.locator("link[rel=apple-touch-icon]").getAttribute("href");
  for (const src of [...manifest.icons.map((icon) => icon.src), apple ?? ""]) {
    const icon = await page.request.get(src);
    expect(icon.headers()["content-type"], src).toBe("image/png");
  }

  await page.goto("/strefa");
  await expect(page.locator("link[rel=manifest]")).toHaveCount(0);
  await expect(page.locator("link[rel=apple-touch-icon]")).toHaveCount(0);
});

test("„Więcej” mówi, jak dodać panel do telefonu", async ({ page }) => {
  await logIn(page.request, await personWithPhone());
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/wiecej");
  await expect(page.getByRole("heading", { name: "Panel na ekranie telefonu" })).toBeVisible();
  await expect(page.getByText(/Do ekranu początkowego/)).toBeVisible();
});
