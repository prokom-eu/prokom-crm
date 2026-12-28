import { headers } from "next/headers";

import { LOCAL_API } from "./rewrites";

// Kto pyta i skąd: to samo, co Nginx podaje API przy zwykłym żądaniu (docs/03 §7).
const PASSED_ON = ["cookie", "host", "x-forwarded-proto", "x-real-ip"];
const SESSION = ["__Host-sessionid", "sessionid"];
const LONGEST_WAIT = 2000;

/** Błąd wdrożenia, nie chwilowy kłopot: strona ma go pokazać, a nie przemilczeć. */
export class MissingApiAddress extends Error {
  constructor() {
    super("API_INTERNAL_ORIGIN is not set");
  }
}

function apiOrigin(): string {
  const local = process.env.NODE_ENV === "development" ? LOCAL_API : undefined;
  const origin = process.env.API_INTERNAL_ORIGIN ?? process.env.API_ORIGIN ?? local;
  if (!origin) throw new MissingApiAddress();
  return origin;
}

/**
 * Pytanie serwera strony do API w imieniu osoby, która ją otwiera. Nigdy nie trafia do pamięci.
 * `null`: nikt nie jest zalogowany, więc nie ma o kogo pytać.
 */
export async function askApi(path: `/api/v1/${string}`): Promise<Response | null> {
  // why: najpierw nagłówki; po nich Next wie, że strony nie wolno zbudować z góry dla wszystkich.
  const incoming = await headers();
  const origin = apiOrigin();
  const cookies = (incoming.get("cookie") ?? "").split("; ").map((cookie) => cookie.split("=")[0]);
  if (!SESSION.some((name) => cookies.includes(name))) return null;
  const passedOn = PASSED_ON.flatMap((name) => {
    const value = incoming.get(name);
    return value === null ? [] : [[name, value] as [string, string]];
  });
  return fetch(`${origin}${path}`, {
    // why: przeglądarka nie zobaczy tej odpowiedzi, więc nie dostałaby nowego terminu sesji.
    headers: [...passedOn, ["x-session-prolong", "no"]],
    cache: "no-store",
    // why: przekierowanie zaniosłoby ciasteczko sesji pod inny adres.
    redirect: "error",
    signal: AbortSignal.timeout(LONGEST_WAIT),
  });
}
