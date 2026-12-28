import { unstable_rethrow } from "next/navigation";

import type { components } from "@/shared/api/schema";
import { askApi, MissingApiAddress } from "@/shared/api/server";

export type Session = components["schemas"]["Session"];

export const NOBODY: Session = { state: "anonymous", methods: [] };

/** Na którym kroku logowania jest osoba. `null` to „nie wiem”, a więc odmowa wejścia do panelu. */
export async function readSession(): Promise<Session | null> {
  try {
    const response = await askApi("/api/v1/auth/session");
    if (response === null) return NOBODY;
    const answer: unknown = response.ok ? await response.json() : null;
    return isSession(answer) ? answer : null;
  } catch (error) {
    unstable_rethrow(error);
    if (error instanceof MissingApiAddress) throw error;
    return null;
  }
}

function isSession(answer: unknown): answer is Session {
  return typeof answer === "object" && answer !== null && "state" in answer && "methods" in answer;
}
