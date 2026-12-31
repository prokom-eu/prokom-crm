import { api } from "@/shared/api/client";
import { answerOf } from "@/shared/api/problem";
import type { components } from "@/shared/api/schema";

type Schemas = components["schemas"];
export type Day = Schemas["Day"];
export type DayItem = Schemas["DayItem"];
export type DoneItem = Schemas["DoneItem"];

/** Czyj dzień: mój, całej firmy albo osoby o tym identyfikatorze. */
export type Whose = "MINE" | "COMPANY" | (string & {});

/** Pytanie w tle nie udaje pracy człowieka, więc nie przedłuża sesji. */
export function fetchDay(whose: Whose, { isInBackground = false } = {}): Promise<Day> {
  const quietly = isInBackground ? { headers: { "X-Session-Prolong": "no" } } : {};
  if (whose === "MINE") return answerOf(api.GET("/api/v1/today", quietly));
  if (whose === "COMPANY") return answerOf(api.GET("/api/v1/today/company", quietly));
  const params = { path: { id: whose } };
  return answerOf(api.GET("/api/v1/today/people/{id}", { params, ...quietly }));
}

export const fetchPeople = async () => (await answerOf(api.GET("/api/v1/today/people"))).people;
