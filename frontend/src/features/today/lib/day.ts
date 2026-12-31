import { caseAddress } from "@/features/cases/lib/cases";
import { type Due, dueAt } from "@/features/cases/lib/due";
import { formatWhen } from "@/shared/format";

import type { DayItem } from "../api";
import { texts } from "../texts";

const TILES = 4;
const MINUTE = 60_000;

/** Najpilniejsza, najwyżej cztery kafle i reszta. Kolejność przychodzi z serwera. */
export function layOut(items: DayItem[]) {
  const today = items.filter(({ situation }) => situation !== "TOMORROW");
  return {
    count: today.length,
    first: today[0],
    tiles: today.slice(1, 1 + TILES),
    rest: [...today.slice(1 + TILES), ...items.filter((item) => !today.includes(item))],
  };
}

const waitsForAnswer = ({ kind, progress }: DayItem) => kind === "CASE" && !progress?.is_answered;

/** Dlaczego to jest w kolejce, jednym zdaniem. */
export function reasonOf(item: DayItem): string {
  const { situation, kind, needs_reaction } = item;
  if (situation === "DRAFT") return texts.late.DRAFT;
  if (situation !== "LATE") return texts.situations[situation];
  return texts.late[needs_reaction && waitsForAnswer(item) ? "answer" : kind];
}

export function dueOf({ situation, until }: DayItem, now: Date): Due {
  if (situation === "DRAFT") return { tone: "danger", text: texts.written(formatWhen(until, now)) };
  return dueAt(until, now);
}

/** Licznik na karcie głównej: ile zostało albo ile już po terminie. */
export function leftOf({ situation, until }: DayItem, now: Date): string {
  if (situation === "DRAFT") return texts.written(formatWhen(until, now));
  const minutes = Math.round((Date.parse(until) - now.getTime()) / MINUTE);
  const days = Math.floor(Math.abs(minutes) / 1440);
  if (days > 0) return minutes > 0 ? texts.daysLeft(days) : texts.over(texts.days(days));
  const time = durationOf(Math.abs(minutes));
  return minutes > 0 ? texts.left(time) : texts.over(time);
}

function durationOf(minutes: number): string {
  const hours = Math.floor(minutes / 60);
  return hours > 0
    ? `${String(hours)} godz. ${String(minutes % 60)} min`
    : `${String(minutes)} min`;
}

/** Komu pomagamy. Pusty tekst, gdy przy tej rzeczy nie ma klienta. */
export const customerOf = ({ customer, has_hidden_customer }: DayItem) =>
  customer?.name ?? (has_hidden_customer ? texts.hidden : "");

/** Kto się tym zajmuje. Przy swoim dniu mówi tylko o sprawie, której nikt jeszcze nie wziął. */
export function whoOf({ kind, person_id, person_name }: DayItem, withPeople: boolean): string {
  if (kind === "CASE" && !person_id) return texts.nobody;
  return withPeople ? person_name : "";
}

/** Gdzie jest cała reszta. Cudzego szkicu i zadania bez sprawy nie ma gdzie otworzyć. */
export function addressOf(item: DayItem, me: string | undefined): string | undefined {
  if (item.case) return caseAddress(item.case.id);
  if (item.person_id !== me) return undefined;
  return item.kind === "DRAFT" ? "/szybko" : "/zadania";
}

/**
 * Gotowa wiadomość, tylko gdy to klient czeka na nas. Nie ma w niej tytułu sprawy ani treści
 * obietnicy, bo to nasze notatki. Termin naszego następnego kroku to nie obietnica odpowiedzi.
 */
export function messageFor(item: DayItem, me: string, now: Date): string | undefined {
  if (item.kind === "PROMISE" && item.situation === "LATE") return texts.message.promise(me);
  if (!waitsForAnswer(item)) return undefined;
  if (item.needs_reaction) return texts.message.late(me);
  if (item.situation !== "ANSWER" && item.situation !== "FAULT") return undefined;
  if (Date.parse(item.until) <= now.getTime()) return texts.message.late(me);
  return texts.message.waiting(formatWhen(item.until, now), me);
}
