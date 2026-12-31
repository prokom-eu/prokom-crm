import { api } from "@/shared/api/client";
import { answerOf } from "@/shared/api/problem";
import type { components } from "@/shared/api/schema";

export type Hit = components["schemas"]["Hit"];
export type Proposal = components["schemas"]["Proposal"];

// why: przy zawieszonej sieci Enter czekałby bez końca, a zapis nowej sprawy działa bez niej.
const LONGEST_WAIT = 3000;

const sent = (text: string) => ({ body: { text }, signal: AbortSignal.timeout(LONGEST_WAIT) });

/** Tekst idzie w treści, a nie w adresie, żeby telefon klienta nie został w logach. */
export const search = async (text: string) =>
  (await answerOf(api.POST("/api/v1/search", sent(text)))).hits;

/** Co znaczy to zdanie. Niczego nie zapisuje. */
export const parse = async (text: string) =>
  (await answerOf(api.POST("/api/v1/command/parse", sent(text)))).proposals;
