import createClient from "openapi-fetch";

import { csrf } from "./csrf";
import type { paths } from "./schema";

/** Klient API z typami z kontraktu `shared/openapi.yaml` (ADR 0004). */
export const api = createClient<paths>({
  // why: ten sam adres co strona, bo ciasteczko sesji ma nie opuszczać tej domeny (docs/03 §7).
  baseUrl: typeof window === "undefined" ? "" : window.location.origin,
  fetch: (request) => fetch(request),
});
api.use(csrf);
