import type { ReactNode } from "react";

export interface Entry {
  id: string;
  group: "screens" | "actions" | "capture";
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

/** Każde wpisane słowo ma być kawałkiem nazwy albo obszaru. Najpierw nazwy, które tak się zaczynają. */
export function find(entries: Entry[], text: string): Entry[] {
  const words = plain(text).split(/\s+/).filter(Boolean);
  const [first] = words;
  if (first === undefined) return entries;
  const found = entries.filter(({ label, detail = "" }) => {
    const name = plain(`${label} ${detail}`);
    return words.every((word) => name.includes(word));
  });
  const startsWell = ({ label }: Entry) => plain(label).startsWith(first);
  // why: grupy muszą zostać razem, bo strzałki idą po kolei tak, jak widać na ekranie.
  return (["screens", "actions"] as const).flatMap((group) => {
    const inGroup = found.filter((entry) => entry.group === group);
    return [...inGroup.filter(startsWell), ...inGroup.filter((entry) => !startsWell(entry))];
  });
}
