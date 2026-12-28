import { ApiProblem } from "@/shared/api/problem";

import { texts } from "../texts";
import { PasskeyRefused, PasskeysUnsupported } from "./passkeys";

const { advice } = texts;
const REFUSALS = new Map<string, string>([
  ["invalid_credentials", advice.credentials],
  ["invalid_second_factor", advice.code],
  ["invalid_code", advice.code],
]);

export const isLoggedOut = (error: Error) => error instanceof ApiProblem && error.status === 401;

export const isWrongCode = (error: Error | null) =>
  error instanceof ApiProblem && ["invalid_second_factor", "invalid_code"].includes(error.code);

/** Co zrobić dalej, a nie sam opis kłopotu. */
export function adviceFor(error: Error): string {
  if (error instanceof PasskeyRefused) return advice.passkey;
  if (error instanceof PasskeysUnsupported) return advice.passkeyUnsupported;
  if (!(error instanceof ApiProblem)) return advice.offline;
  if (error.status === 429) return advice.tooMany(Math.ceil((error.retryAfter ?? 0) / 60));
  return REFUSALS.get(error.code) ?? advice.broken;
}
