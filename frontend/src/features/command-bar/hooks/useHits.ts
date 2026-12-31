import { type Query, useQuery, useQueryClient } from "@tanstack/react-query";

import { useMe } from "@/features/account/hooks/useMe";
import { queryKeys } from "@/shared/api/queryKeys";
import { useSettled } from "@/shared/useSettled";

import { type Hit, parse, type Proposal, search } from "../api";

const PAUSE_MS = 120;
const SHORTEST = 2;
/** Dłuższego serwer nie przyjmie: to wklejony mail, a nie pytanie. */
const LONGEST = 200;
const NO_HITS: Hit[] = [];
const NO_PROPOSALS: Proposal[] = [];
// why: bez sieci zapytanie ma się od razu nie udać, a nie czekać na jej powrót razem z Enterem.
const AT_ONCE = { networkMode: "always", retry: false } as const;
const searching = (text: string) => ({
  ...AT_ONCE,
  queryKey: queryKeys.search(text),
  queryFn: () => search(text),
});
const parsing = (text: string) => ({
  ...AT_ONCE,
  queryKey: queryKeys.command(text),
  queryFn: () => parse(text),
  // why: propozycja coś zapisuje. Nie może się podmienić w tle ani wrócić z pamięci po chwili.
  staleTime: Infinity,
  gcTime: 0,
});

/** Dopisany albo skasowany koniec tego samego tekstu. */
const isOneTyping = (before: unknown, now: string) =>
  typeof before === "string" &&
  before.length >= SHORTEST &&
  (now.startsWith(before) || before.startsWith(now));

/** Poprzedni wynik zostaje na chwilę, żeby okno nie skakało, ale tylko w trakcie jednego pisania. */
const whileTyping = (text: string) => (last: Hit[] | undefined, asked?: Pick<Query, "queryKey">) =>
  isOneTyping(asked?.queryKey[1], text) ? last : undefined;

/** Klienci, sprawy i szkice pasujące do tekstu i to, co z tego zdania rozumie serwer. */
export function useHits(typed: string) {
  const client = useQueryClient();
  const { data: me } = useMe();
  const canSearch = me?.permissions.includes("search.use") ?? false;
  const wanted = typed.trim();
  const text = useSettled(wanted, PAUSE_MS);
  const isAsked = canSearch && wanted.length >= SHORTEST && wanted.length <= LONGEST;
  const enabled = isAsked && text.length >= SHORTEST;
  // Dwa pytania, żeby wolniejsze nie chowało odpowiedzi na szybsze.
  const found = useQuery({ ...searching(text), enabled, placeholderData: whileTyping(text) });
  const understood = useQuery({ ...parsing(text), enabled });
  const isCurrent = isAsked && text === wanted;
  return {
    canSearch,
    hits: isAsked && isOneTyping(text, wanted) ? (found.data ?? NO_HITS) : NO_HITS,
    proposals: isCurrent ? (understood.data ?? NO_PROPOSALS) : NO_PROPOSALS,
    isSearching:
      isAsked && (!isCurrent || found.isPending || found.isPlaceholderData || understood.isPending),
    failed: isAsked && whatFailed(found.isError, understood.isError),
    /** Od razu, bez czekania na przerwę w pisaniu: ktoś już nacisnął Enter. */
    ask: async () => {
      const [hits, proposals] = await Promise.all([
        client.query(searching(wanted)).catch(() => NO_HITS),
        client.query(parsing(wanted)).catch(() => NO_PROPOSALS),
      ]);
      return { hits, proposals };
    },
  };
}

function whatFailed(isSearchDown: boolean, isParseDown: boolean): "search" | "commands" | false {
  if (isSearchDown) return "search";
  return isParseDown && "commands";
}
