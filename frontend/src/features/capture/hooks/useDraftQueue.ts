import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useState, useSyncExternalStore } from "react";

import { adviceFromServer } from "@/features/forms/lib/advice";
import { queryKeys } from "@/shared/api/queryKeys";

import { server } from "../api";
import { createQueue } from "../lib/queue";
import { deviceStore } from "../storage";

const TRY_EVERY = 60_000;

/** Kolejka zapisów tej osoby. Wysyła się po wejściu, po powrocie sieci i co minutę. */
export function useDraftQueue(personId: string | undefined) {
  const client = useQueryClient();
  const [queue] = useState(() =>
    createQueue({
      store: deviceStore(),
      server,
      explain: adviceFromServer,
      onSent: () => void client.invalidateQueries({ queryKey: queryKeys.drafts }),
    }),
  );
  const { waiting, isSending } = useSyncExternalStore(
    queue.subscribe,
    queue.current,
    queue.current,
  );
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
  return { queue, waiting, isSending };
}
