import { headers } from "next/headers";

import { LOCAL_API } from "./rewrites";

// Kto pyta i skąd: to samo, co Nginx podaje API przy zwykłym żądaniu (docs/03 §7).
const PASSED_ON = ["cookie", "host", "x-forwarded-proto", "x-real-ip"];
const LONGEST_WAIT = 2000;

function apiOrigin(): string {
  const local = process.env.NODE_ENV === "development" ? LOCAL_API : undefined;
  const origin = process.env.API_INTERNAL_ORIGIN ?? process.env.API_ORIGIN ?? local;
  if (!origin) throw new Error("API_INTERNAL_ORIGIN is not set");
  return origin;
}

/** Pytanie serwera strony do API w imieniu osoby, która ją otwiera. Nigdy nie trafia do pamięci. */
export async function askApi(path: `/api/v1/${string}`): Promise<Response | null> {
  const origin = apiOrigin();
  const incoming = await headers();
  if (!incoming.has("cookie")) return null;
  const passedOn = PASSED_ON.flatMap((name) => {
    const value = incoming.get(name);
    return value === null ? [] : [[name, value] as [string, string]];
  });
  return fetch(`${origin}${path}`, {
    headers: passedOn,
    cache: "no-store",
    // why: przekierowanie zaniosłoby ciasteczko sesji pod inny adres.
    redirect: "error",
    signal: AbortSignal.timeout(LONGEST_WAIT),
  });
}
