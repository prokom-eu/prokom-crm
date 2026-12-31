import { api } from "@/shared/api/client";
import { answerOf } from "@/shared/api/problem";
import type { components } from "@/shared/api/schema";

export type Hit = components["schemas"]["Hit"];

// why: przy zawieszonej sieci Enter czekałby bez końca, a zapis nowej sprawy działa bez niej.
const LONGEST_WAIT = 3000;

/** Tekst idzie w treści, a nie w adresie, żeby telefon klienta nie został w logach. */
export const search = async (text: string) =>
  (
    await answerOf(
      api.POST("/api/v1/search", {
        body: { text },
        signal: AbortSignal.timeout(LONGEST_WAIT),
      }),
    )
  ).hits;
