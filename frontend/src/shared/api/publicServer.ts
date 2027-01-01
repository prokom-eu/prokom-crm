import { headers } from "next/headers";

import { apiOrigin, passedOn } from "./origin";

// Dłużej niż przy pytaniu o wygląd: bez odpowiedzi klient nie zobaczy oferty wcale.
const LONGEST_WAIT = 5000;
// Skąd ktoś pyta: od tego zależy limit prób. Ciasteczek tu nie ma, bo pytanie jest bez osoby.
const PASSED_ON = ["host", "x-forwarded-proto", "x-real-ip"];

/** Pytanie serwera strony do publicznego API. Nigdy nie trafia do pamięci. */
export async function askPublicApi(
  path: `/api/public/v1/${string}`,
  own: Record<string, string>,
): Promise<Response> {
  const asking = passedOn(await headers(), PASSED_ON);
  return fetch(`${apiOrigin()}${path}`, {
    headers: [...asking, ...Object.entries(own)],
    cache: "no-store",
    // why: przekierowanie zaniosłoby token pod inny adres.
    redirect: "error",
    signal: AbortSignal.timeout(LONGEST_WAIT),
  });
}
