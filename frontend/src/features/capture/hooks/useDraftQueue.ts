import { type QueryClient, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState, useSyncExternalStore } from "react";

import { adviceFromServer } from "@/features/forms/lib/advice";
import { queryKeys } from "@/shared/api/queryKeys";

import { fetchDrafts, server } from "../api";
import { type Asking, createQueue } from "../lib/queue";
import { deviceStore } from "../storage";

const TRY_EVERY = 60_000;

/** Lista na ekranie dostaje nowy szkic, ale samo wysyłanie w tle nie udaje pracy człowieka. */
async function showSent(client: QueryClient, asking: Asking) {
  const { drafts: queryKey } = queryKeys;
  if (!asking.isInBackground) {
    void client.invalidateQueries({ queryKey: queryKeys.day });
    return client.invalidateQueries({ queryKey });
  }
  await client.invalidateQueries({ queryKey, refetchType: "none" });
  const shown = client.getQueryCache().find({ queryKey, type: "active" });
  if (!shown) return;
  // Gdy się nie uda, lista odświeży się przy następnym wejściu.
  await client.query({ queryKey, queryFn: () => fetchDrafts(asking) }).catch(() => undefined);
}

/** Kolejka zapisów tej osoby. Wysyła się po wejściu, po powrocie sieci i co minutę. */
export function useDraftQueue(personId: string | undefined) {
  const client = useQueryClient();
  const [queue] = useState(() =>
    createQueue({
      store: deviceStore(),
      server,
      explain: adviceFromServer,
      onSent: (asking) => void showSent(client, asking),
    }),
  );
  const state = useSyncExternalStore(queue.subscribe, queue.current, queue.current);
  useEffect(() => {
    if (!personId) return;
    const send = () => void queue.send(personId);
    send();
    window.addEventListener("online", send);
    // why: telefon bywa „w sieci”, która nie działa, więc samo zdarzenie nie wystarczy.
    const timer = setInterval(() => {
      if (navigator.onLine) send();
    }, TRY_EVERY);
    return () => {
      window.removeEventListener("online", send);
      clearInterval(timer);
    };
  }, [queue, personId]);
  return { queue, state };
}
