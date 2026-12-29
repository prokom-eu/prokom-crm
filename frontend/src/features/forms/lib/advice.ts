import { adviceFor } from "@/features/auth/lib/advice";
import { ApiProblem } from "@/shared/api/problem";

const CONFLICTS = ["catalog_changed", "customer_changed"];

/** Ktoś zmienił to wcześniej. */
export const isConflict = (error: unknown) =>
  error instanceof ApiProblem && CONFLICTS.includes(error.code);

/** Brak prawa i nieistniejący rekord: serwer celowo ich nie rozróżnia. */
export const isRefused = (error: unknown) =>
  error instanceof ApiProblem && [403, 404].includes(error.status);

const EXPLAINED = [400, 403, 404, 409];

/** Reguły klocków serwer tłumaczy sam, pełnym zdaniem. */
export function adviceFromServer(error: Error): string {
  const isRule =
    error instanceof ApiProblem && EXPLAINED.includes(error.status) && error.code !== "invalid";
  return isRule && error.message ? error.message : adviceFor(error);
}
