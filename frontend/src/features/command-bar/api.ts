import { api } from "@/shared/api/client";
import { answerOf } from "@/shared/api/problem";
import type { components } from "@/shared/api/schema";

export type Hit = components["schemas"]["Hit"];
export type Proposal = components["schemas"]["Proposal"];

export interface Found {
  hits: Hit[];
  proposals: Proposal[];
  /** Wyszukiwarka nie odpowiedziała, a samo rozpoznane zdanie jest. */
  hasFailed: boolean;
}

// why: przy zawieszonej sieci Enter czekałby bez końca, a zapis nowej sprawy działa bez niej.
const LONGEST_WAIT = 3000;

/** Tekst idzie w treści, a nie w adresie, żeby telefon klienta nie został w logach. */
export async function ask(text: string): Promise<Found> {
  const sent = { body: { text }, signal: AbortSignal.timeout(LONGEST_WAIT) };
  const [found, understood] = await Promise.allSettled([
    answerOf(api.POST("/api/v1/search", sent)),
    answerOf(api.POST("/api/v1/command/parse", sent)),
  ]);
  if (found.status === "rejected" && understood.status === "rejected") throw found.reason;
  return {
    hits: found.status === "fulfilled" ? found.value.hits : [],
    proposals: understood.status === "fulfilled" ? understood.value.proposals : [],
    hasFailed: found.status === "rejected",
  };
}
