import { LOCAL_API } from "./rewrites";

export const LONGEST_WAIT = 2000;

/** Błąd wdrożenia, nie chwilowy kłopot: strona ma go pokazać, a nie przemilczeć. */
export class MissingApiAddress extends Error {
  constructor() {
    super("API_INTERNAL_ORIGIN is not set");
  }
}

/** Adres API widziany przez serwer strony. */
export function apiOrigin(): string {
  const local = process.env.NODE_ENV === "development" ? LOCAL_API : undefined;
  const origin = process.env.API_INTERNAL_ORIGIN ?? process.env.API_ORIGIN ?? local;
  if (!origin) throw new MissingApiAddress();
  return origin;
}
