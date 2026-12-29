import { keepPreviousData, useInfiniteQuery } from "@tanstack/react-query";

import { queryKeys } from "@/shared/api/queryKeys";
import { useSettled } from "@/shared/useSettled";

import { type Search, searchCustomers } from "../api";
import { type Filter, searchOf } from "../lib/customers";

/** Klienci według filtra i tekstu, strona po stronie. */
export function useCustomerSearch(filter: Filter, typed: string, me = "") {
  const text = useSettled(typed.trim());
  const asked = searchOf(filter, text, me);
  const found = useInfiniteQuery({
    queryKey: queryKeys.customerSearch(asked),
    queryFn: ({ pageParam }) =>
      searchCustomers({ ...asked, ...(pageParam && { after: pageParam }) }),
    initialPageParam: undefined as Search["after"],
    getNextPageParam: ({ rows, has_more }) => {
      const last = rows.at(-1);
      return has_more && last ? { id: last.id, name: last.name } : undefined;
    },
    // why: numer konta przychodzi osobno, a pytanie o puste konto serwer odrzuca.
    enabled: filter !== "MINE" || me !== "",
    // Poprzedni wynik zostaje, dopóki nie przyjdzie nowy, więc lista nie miga przy pisaniu.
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
