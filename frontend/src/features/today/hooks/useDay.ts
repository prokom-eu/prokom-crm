import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect } from "react";

import { queryKeys } from "@/shared/api/queryKeys";

import { fetchDay, type Whose } from "../api";

const EVERY = 2 * 60_000;

/** Kolejka dnia. Ekran bywa otwarty cały dzień, więc nowe zgłoszenie przychodzi samo. */
export function useDay(whose: Whose) {
  const client = useQueryClient();
  useEffect(() => {
    const timer = setInterval(() => {
      if (!mayRefresh()) return;
      const queryFn = () => fetchDay(whose, { isInBackground: true });
      // Gdy się nie uda, zostaje poprzedni stan i następna próba za chwilę.
      client.query({ queryKey: queryKeys.dayOf(whose), queryFn }).catch(() => undefined);
    }, EVERY);
    return () => {
      clearInterval(timer);
    };
  }, [client, whose]);
  return useQuery({
    queryKey: queryKeys.dayOf(whose),
    queryFn: () => fetchDay(whose),
    refetchOnWindowFocus: () => !isWriting(),
  });
}

function mayRefresh() {
  return navigator.onLine && document.visibilityState === "visible" && !isWriting();
}

/** Nowa najpilniejsza sprawa zabrałaby sprzed oczu wiadomość, którą ktoś właśnie poprawia. */
const isWriting = () => document.activeElement instanceof HTMLTextAreaElement;
