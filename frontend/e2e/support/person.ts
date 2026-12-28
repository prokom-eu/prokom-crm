import { execFile } from "node:child_process";
import { randomUUID } from "node:crypto";

import { type APIRequestContext, expect, type Page, request, test } from "@playwright/test";

import { currentCode, previousCode } from "./totp";

type Role = "OWNER" | "SALES" | "SHOP" | "TIME_ONLY";

export interface NewPerson {
  email: string;
  password: string;
}

export interface Person extends NewPerson {
  secret: string;
}

/** Zmyślone konto przed pierwszym logowaniem: samo hasło, bez telefonu. */
export async function newPerson({
  role = "SALES",
  name = "Paulina Próbna",
}: { role?: Role; name?: string } = {}): Promise<NewPerson> {
  const person = { email: `proba-${randomUUID()}@example.test`, password: randomUUID() };
  const script = "../frontend/e2e/support/account.py";
  await new Promise<void>((resolve, reject) => {
    const started = execFile(
      "uv",
      ["run", "python", script, role, person.email, name],
      { cwd: "../backend" },
      (error) => {
        if (error) reject(new Error(error.message));
        else resolve();
      },
    );
    started.stdin?.end(person.password);
  });
  return person;
}

/** Zmyślone konto z włączoną aplikacją z kodami; bieżący kod jest jeszcze niewykorzystany. */
export async function personWithPhone(options?: Parameters<typeof newPerson>[0]): Promise<Person> {
  const person = await newPerson(options);
  const { baseURL } = test.info().project.use;
  const api = await request.newContext(baseURL ? { baseURL } : {});
  await givePassword(api, person);
  const { secret } = (await send(api, "enrollment/totp", {})) as { secret: string };
  await send(api, "enrollment/totp/confirm", { code: await previousCode(secret) });
  await api.dispose();
  return { ...person, secret };
}

/** Loguje przez API, dla testów, które sprawdzają coś innego niż samo logowanie. */
export async function logIn(api: APIRequestContext, person: Person) {
  await givePassword(api, person);
  await send(api, "second-factor/totp", { code: currentCode(person.secret) });
}

/** Pierwszy krok na ekranie logowania. Przycisk działa dopiero, gdy stronę przejmą skrypty. */
export async function givePasswordOn(page: Page, { email, password }: NewPerson) {
  await page.getByLabel("E-mail firmowy").fill(email);
  await page.getByLabel("Hasło", { exact: true }).fill(password);
  await page.getByRole("button", { name: "Dalej" }).click();
}

async function givePassword(api: APIRequestContext, { email, password }: NewPerson) {
  await api.get("/api/v1/auth/session");
  await send(api, "login", { email, password });
}

async function send(api: APIRequestContext, step: string, data: object): Promise<unknown> {
  const { cookies } = await api.storageState();
  const token = cookies.find((cookie) => cookie.name === "csrftoken")?.value ?? "";
  const response = await api.post(`/api/v1/auth/${step}`, {
    data,
    headers: { "X-CSRFToken": token },
  });
  // why: sama liczba, bo odpowiedź może zawierać sekret, a wynik testu trafia do logów.
  expect(response.status(), step).toBe(200);
  return response.json();
}

/** Odpowiedź API dla osoby, która potwierdziła, że to ona, ponad 10 minut temu. */
export async function refuseUntilConfirmed(page: Page, action: string) {
  const code = "confirmation_required";
  await page.route(`**/api/v1/auth/${action}`, (route) =>
    route.fulfill({ status: 403, json: { status: 403, code, title: code } }),
  );
}
