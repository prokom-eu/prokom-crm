import { keepPreviousData, useInfiniteQuery, useQuery } from "@tanstack/react-query";

import { queryKeys } from "@/shared/api/queryKeys";
import { useSettled } from "@/shared/useSettled";

import { fetchChoices, searchCases } from "../api";
import { type Filters, searchOf } from "../lib/cases";

/** Etapy, warunki i powody zamknięcia. */
export const useChoices = () =>
  useQuery({ queryKey: queryKeys.caseChoices, queryFn: fetchChoices });

/** Sprawy według filtrów i tekstu, od najnowszych. Tablica i lista pytają tak samo. */
export function useCaseSearch(filters: Filters, typed: string, me = "") {
  const text = useSettled(typed.trim());
  const asked = searchOf(filters, text, me);
  const found = useInfiniteQuery({
    queryKey: queryKeys.caseSearch(asked),
    queryFn: ({ pageParam }) => searchCases({ ...asked, ...(pageParam && { after: pageParam }) }),
    initialPageParam: "",
    getNextPageParam: ({ rows, has_more }) => (has_more ? rows.at(-1)?.id : undefined),
    // why: numer konta przychodzi osobno, a pytanie o puste konto serwer odrzuca.
    enabled: filters.whose !== "MINE" || me !== "",
    // Poprzedni wynik zostaje, dopóki nie przyjdzie nowy, więc ekran nie miga przy pisaniu.
    placeholderData: keepPreviousData,
  });
  return {
    found,
    text,
    rows: found.data?.pages.flatMap((page) => page.rows),
    // why: dopóki wisi poprzedni wynik, nie wiadomo, czy nowego naprawdę nie ma.
    isSearching: found.isPending || found.isPlaceholderData,
  };
}
