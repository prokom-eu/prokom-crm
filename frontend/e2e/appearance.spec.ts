import { expect, test } from "@playwright/test";

import { logIn, newPerson } from "./support/person";

const NORTH_NIGHT = "rgb(8, 15, 24)";

test("wygląd zmienia się od razu, zostaje po odświeżeniu i na drugim urządzeniu", async ({
  page,
  context,
  browser,
}) => {
  const person = await newPerson();
  await logIn(context, person);
  await page.goto("/wyglad");

  const saved = () =>
    page.waitForResponse((answer) => answer.request().method() === "PUT" && answer.ok());
  const paletteSaved = saved();
  await page.getByRole("radio", { name: "Północ" }).click();
  await expect(page.locator("html")).toHaveAttribute("data-palette", "north");
  await paletteSaved;
  const sizeSaved = saved();
  await page.getByRole("radio", { name: "Największa" }).click();
  await sizeSaved;

  const reloaded = await page.reload();
  // Strona jednej osoby nie może zostać w żadnej pamięci po drodze.
  expect(reloaded?.headers()["cache-control"]).toMatch(/private.*no-store/);
  await expect(page.getByRole("radio", { name: "Północ" })).toBeChecked();
  await expect(page.getByRole("radio", { name: "Największa" })).toBeChecked();

  // Drugie urządzenie woli jasny tryb i nie ma skryptów: kolor musi przyjść z serwera, więc jest
  // już w pierwszym odmalowanym kadrze. Sesja ta sama, bo kod z telefonu działa raz.
  const other = await browser.newContext({
    javaScriptEnabled: false,
    colorScheme: "light",
    storageState: await context.storageState(),
  });
  const seen = await other.newPage();
  await seen.goto("/wyglad");
  await expect(seen.locator("body")).toHaveCSS("background-color", NORTH_NIGHT);
  await expect(seen.locator("html")).toHaveCSS("font-size", "19.2px");
  await other.close();

  const stranger = await browser.newContext({ javaScriptEnabled: false });
  const strangerPage = await stranger.newPage();
  await strangerPage.goto("/wyglad");
  await expect(strangerPage.locator("html")).toHaveAttribute("data-palette", "forest");
  await stranger.close();
});
