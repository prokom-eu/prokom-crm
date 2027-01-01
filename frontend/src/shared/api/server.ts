import { headers } from "next/headers";

import { apiOrigin, LONGEST_WAIT } from "./origin";

export { MissingApiAddress } from "./origin";

// Kto pyta i skąd: to samo, co Nginx podaje API przy zwykłym żądaniu (docs/03 §7).
const PASSED_ON = ["cookie", "host", "x-forwarded-proto", "x-real-ip"];
const SESSION = ["__Host-sessionid", "sessionid"];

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
