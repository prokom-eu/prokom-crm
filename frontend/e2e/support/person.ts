import { execFile } from "node:child_process";
import { promisify } from "node:util";

import { type BrowserContext, expect } from "@playwright/test";

import { codeFrom } from "./totp";

export interface Person {
  email: string;
  password: string;
  secret: string;
  recoveryCodes: string[];
}

type Role = "OWNER" | "SALES" | "SHOP" | "TIME_ONLY";

/** Zakłada zmyślone konto z włączoną aplikacją z kodami. */
export async function newPerson(role: Role = "SALES"): Promise<Person> {
  const script = "../frontend/e2e/support/account.py";
  const { stdout } = await promisify(execFile)("uv", ["run", "python", script, role], {
    cwd: "../backend",
  });
  return JSON.parse(stdout) as Person;
}

/** Loguje przez API, dla testów, które sprawdzają coś innego niż samo logowanie. */
export async function logIn(context: BrowserContext, person: Person) {
  await context.request.get("/api/v1/auth/session");
  const send = async (step: string, data: object) => {
    const cookies = await context.cookies();
    const token = cookies.find((cookie) => cookie.name === "csrftoken")?.value ?? "";
    const response = await context.request.post(`/api/v1/auth/${step}`, {
      data,
      headers: { "X-CSRFToken": token },
    });
    expect(response.status(), await response.text()).toBe(200);
  };
  await send("login", { email: person.email, password: person.password });
  await send("second-factor/totp", { code: codeFrom(person.secret) });
}
