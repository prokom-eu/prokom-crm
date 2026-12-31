import { type Query, useQuery, useQueryClient } from "@tanstack/react-query";

import { useMe } from "@/features/account/hooks/useMe";
import { queryKeys } from "@/shared/api/queryKeys";
import { useSettled } from "@/shared/useSettled";

import { type Hit, search } from "../api";

const PAUSE_MS = 120;
const SHORTEST = 2;
/** Dłuższego serwer nie przyjmie: to wklejony mail, a nie pytanie. */
const LONGEST = 200;
const NONE: Hit[] = [];
const question = (text: string) => ({
  queryKey: queryKeys.search(text),
  queryFn: () => search(text),
  // why: bez sieci zapytanie ma się od razu nie udać, a nie czekać na jej powrót razem z Enterem.
  networkMode: "always" as const,
  retry: false,
});

/** Dopisany albo skasowany koniec tego samego tekstu. */
const isOneTyping = (before: unknown, now: string) =>
  typeof before === "string" &&
  before.length >= SHORTEST &&
  (now.startsWith(before) || before.startsWith(now));

/** Poprzedni wynik zostaje na chwilę, żeby okno nie skakało, ale tylko w trakcie jednego pisania. */
const whileTyping = (text: string) => (last: Hit[] | undefined, asked?: Pick<Query, "queryKey">) =>
  isOneTyping(asked?.queryKey[1], text) ? last : undefined;

/** Klienci, sprawy i szkice pasujące do tekstu. */
export function useHits(typed: string) {
  const client = useQueryClient();
  const { data: me } = useMe();
  const canSearch = me?.permissions.includes("search.use") ?? false;
  const wanted = typed.trim();
  const text = useSettled(wanted, PAUSE_MS);
  const isAsked = canSearch && wanted.length >= SHORTEST && wanted.length <= LONGEST;
  const found = useQuery({
    ...question(text),
    enabled: isAsked && text.length >= SHORTEST,
    placeholderData: whileTyping(text),
  });
  return {
    canSearch,
    hits: isAsked && isOneTyping(text, wanted) ? (found.data ?? NONE) : NONE,
    isSearching: isAsked && (text !== wanted || found.isPending || found.isPlaceholderData),
    hasFailed: isAsked && found.isError,
    /** Od razu, bez czekania na przerwę w pisaniu: ktoś już nacisnął Enter. */
    ask: () => client.query(question(wanted)),
  };
}
