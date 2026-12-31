import { keepPreviousData, useQuery, useQueryClient } from "@tanstack/react-query";

import { useMe } from "@/features/account/hooks/useMe";
import { queryKeys } from "@/shared/api/queryKeys";
import { useSettled } from "@/shared/useSettled";

import { type Hit, search } from "../api";

const PAUSE_MS = 120;
const SHORTEST = 2;
const NONE: Hit[] = [];
const question = (text: string) => ({
  queryKey: queryKeys.search(text),
  queryFn: () => search(text),
});

/** Klienci, sprawy i szkice pasujące do tekstu. */
export function useHits(typed: string) {
  const client = useQueryClient();
  const { data: me } = useMe();
  const canSearch = me?.permissions.includes("search.use") ?? false;
  const wanted = typed.trim();
  const text = useSettled(wanted, PAUSE_MS);
  const isAsked = canSearch && wanted.length >= SHORTEST;
  const found = useQuery({
    ...question(text),
    enabled: isAsked && text.length >= SHORTEST,
    // Poprzedni wynik zostaje na chwilę, żeby okno nie skakało przy każdej literze.
    placeholderData: keepPreviousData,
  });
  return {
    canSearch,
    hits: isAsked ? (found.data ?? NONE) : NONE,
    isSearching: isAsked && (text !== wanted || found.isPending || found.isPlaceholderData),
    hasFailed: isAsked && found.isError,
    /** Od razu, bez czekania na przerwę w pisaniu: ktoś już nacisnął Enter. */
    ask: () => client.query(question(wanted)),
  };
}
