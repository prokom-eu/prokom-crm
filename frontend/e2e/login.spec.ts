import { expect, test } from "@playwright/test";

import { givePasswordOn, logIn, newPerson, personWithPhone } from "./support/person";
import { currentCode, previousCode } from "./support/totp";

test("hasło i kod z telefonu wpuszczają, a wylogowanie zamyka panel", async ({ page }) => {
  const person = await personWithPhone();
  await page.goto("/konto");
  await expect(page).toHaveURL("/logowanie?powrot=%2Fkonto");

  await givePasswordOn(page, person);
  await page.getByLabel("Sześć cyfr z telefonu").fill(currentCode(person.secret));
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL("/konto");
  await expect(page.getByText(person.email)).toBeVisible();

  await page.getByRole("button", { name: "Wyloguj się" }).click();
  await expect(page).toHaveURL("/logowanie");
  await page.goto("/");
  await expect(page).toHaveURL("/logowanie");
});

test("pierwsze logowanie daje kody zapasowe, a kod zapasowy wpuszcza bez telefonu", async ({
  page,
}) => {
  const person = await newPerson();
  await page.emulateMedia({ colorScheme: "dark" });
  await page.goto("/logowanie");
  await givePasswordOn(page, person);

  // Odwróconego kodu część aplikacji nie czyta, więc tło jest jasne także w trybie ciemnym.
  const background = page.getByRole("img", { name: /Kod QR/ }).locator("..");
  await expect(background).toHaveCSS("background-color", "rgb(255, 255, 255)");
  const key = page.getByText(/^([A-Z2-7]{4} )+[A-Z2-7]{1,4}$/);
  const secret = ((await key.textContent()) ?? "").replaceAll(" ", "");
  await page.getByLabel("Sześć cyfr z telefonu").fill(await previousCode(secret));
  await page.getByRole("button", { name: "Włącz telefon" }).click();
  const codes = page.getByRole("list", { name: "Kody zapasowe" }).getByRole("listitem");
  await expect(codes).toHaveCount(10);
  const recoveryCode = (await codes.first().textContent()) ?? "";
  await page.getByRole("button", { name: /Mam je zapisane/ }).click();
  await expect(page).toHaveURL("/dzis");

  await page.goto("/konto");
  await page.getByRole("button", { name: "Wyloguj się" }).click();
  await givePasswordOn(page, person);
  await page.getByRole("button", { name: /mam kod zapasowy/ }).click();
  await page.getByLabel("Kod zapasowy").fill(recoveryCode);
  await page.getByRole("button", { name: "Wejdź do systemu" }).click();
  await expect(page).toHaveURL("/dzis");
});

test("klucz dostępu działa zamiast kodu", async ({ page, context }) => {
  const device = await context.newCDPSession(page);
  await device.send("WebAuthn.enable");
  await device.send("WebAuthn.addVirtualAuthenticator", {
    options: {
      protocol: "ctap2",
      transport: "internal",
      hasResidentKey: true,
      hasUserVerification: true,
      isUserVerified: true,
    },
  });
  const person = await personWithPhone();
  await logIn(context.request, person);
  await page.goto("/konto");
  await page.getByLabel("Nazwa urządzenia").fill("Laptop na próbę");
  await page.getByRole("button", { name: "Dodaj klucz" }).click();
  await expect(page.getByText("Laptop na próbę")).toBeVisible();
  await page.getByRole("button", { name: "Wyloguj się" }).click();

  await givePasswordOn(page, person);
  await page.getByRole("button", { name: "Klucz dostępu" }).click();

  await expect(page).toHaveURL("/dzis");
});

test("następna osoba w tej samej karcie nie widzi niczego po poprzedniej", async ({ page }) => {
  // Bez ekranów modułów strona startowa prowadzi prosto do konta.
  const role = "TIME_ONLY";
  const [first, second] = await Promise.all([personWithPhone({ role }), personWithPhone({ role })]);
  await logIn(page.request, first);
  await page.goto("/wyglad");
  await page.getByRole("radio", { name: "Północ" }).click();
  await expect(page.locator("html")).toHaveAttribute("data-palette", "north");
  await page.goto("/konto");
  await expect(page.getByText(first.email)).toBeVisible();
  await page.getByRole("button", { name: "Wyloguj się" }).click();

  await expect(page).toHaveURL("/logowanie");
  await expect(page.locator("html")).toHaveAttribute("data-palette", "forest");
  await givePasswordOn(page, second);
  await page.getByLabel("Sześć cyfr z telefonu").fill(currentCode(second.secret));
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL("/");
  await page.getByRole("main").getByRole("link", { name: "Moje konto" }).click();
  await expect(page.getByText(second.email)).toBeVisible();
  await expect(page.getByText(first.email)).toBeHidden();
  await expect(page.locator("html")).toHaveAttribute("data-palette", "forest");
});
