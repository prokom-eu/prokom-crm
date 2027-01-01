import { headers } from "next/headers";

import { apiOrigin, LONGEST_WAIT } from "./origin";

// Skąd ktoś pyta: od tego zależy limit prób. Ciasteczek tu nie ma, bo pytanie jest bez osoby.
const PASSED_ON = ["host", "x-forwarded-proto", "x-real-ip"];

/** Pytanie serwera strony do publicznego API. Nigdy nie trafia do pamięci. */
export async function askPublicApi(
  path: `/api/public/v1/${string}`,
  own: Record<string, string>,
): Promise<Response> {
  const incoming = await headers();
  const passedOn = PASSED_ON.flatMap((name) => {
    const value = incoming.get(name);
    return value === null ? [] : [[name, value] as [string, string]];
  });
  return fetch(`${apiOrigin()}${path}`, {
    headers: [...passedOn, ...Object.entries(own)],
    cache: "no-store",
    // why: przekierowanie zaniosłoby token pod inny adres.
    redirect: "error",
    signal: AbortSignal.timeout(LONGEST_WAIT),
  });
}
