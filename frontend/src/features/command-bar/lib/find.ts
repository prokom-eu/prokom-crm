import type { ReactNode } from "react";

/** Kolejność grup w oknie (docs/22-pasek.md §1). */
export const GROUPS = [
  "recent",
  "customers",
  "cases",
  "drafts",
  "screens",
  "actions",
  "capture",
] as const;
export type Group = (typeof GROUPS)[number];
export type Filter = "ALL" | "customers" | "cases" | "drafts" | "screens";

export interface Entry {
  id: string;
  group: Group;
  label: string;
  detail?: string | undefined;
  icon: ReactNode;
  run: () => void;
}

/** „Wygląd” i „wyglad” to dla szukającego to samo. */
function plain(text: string): string {
  return text
    .toLowerCase()
    .replaceAll("ł", "l")
    .normalize("NFD")
    .replaceAll(/\p{Diacritic}/gu, "");
}
const startsWell = (text: string) => {
  const [first = ""] = plain(text).trim().split(/\s+/);
  return ({ label }: Entry) => plain(label).startsWith(first);
};

/** Każde wpisane słowo ma być kawałkiem nazwy albo obszaru. Najpierw nazwy, które tak się zaczynają. */
export function find(entries: Entry[], text: string): Entry[] {
  const words = plain(text).split(/\s+/).filter(Boolean);
  if (words.length === 0) return entries;
  const isFirst = startsWell(text);
  return entries
    .filter(({ label, detail = "" }) => {
      const name = plain(`${label} ${detail}`);
      return words.every((word) => name.includes(word));
    })
    .sort((one, other) => Number(isFirst(other)) - Number(isFirst(one)));
}

/** Ktoś pisze nazwę ekranu, więc ten ekran jest pierwszy. */
export function isScreenFirst(entries: Entry[], text: string) {
  const isFirst = startsWell(text);
  return text.trim() !== "" && entries.some((one) => one.group === "screens" && isFirst(one));
}

/**
 * Wszystko, co widać, grupa po grupie, bo strzałki idą tak, jak na ekranie.
 * Ekran, którego nazwa zaczyna się od wpisanego tekstu, jest przed wynikami z serwera: nie może
 * uciec spod Entera, gdy one przyjdą chwilę później.
 */
export function arrange(entries: Entry[], text: string, filter: Filter = "ALL"): Entry[] {
  const order = isScreenFirst(entries, text)
    ? ["screens", ...GROUPS.filter((one) => one !== "screens")]
    : GROUPS;
  return order
    .filter((group) => filter === "ALL" || group === filter || group === "capture")
    .flatMap((group) => entries.filter((entry) => entry.group === group));
}
