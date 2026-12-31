import { useQuery } from "@tanstack/react-query";

import { queryKeys } from "@/shared/api/queryKeys";

import { fetchInbox } from "../api";

/**
 * Bez pytania w tle: każde żądanie przedłuża sesję, więc licznik trzymałby ją otwartą przy pustym
 * biurku (docs/16, S36). Odświeża go zmiana ekranu, powrót do karty
 * przeglądarki i otwarcie listy.
 */
export const useInbox = () => useQuery({ queryKey: queryKeys.inbox, queryFn: fetchInbox });
