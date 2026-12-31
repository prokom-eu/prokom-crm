import { useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import { useMe } from "@/features/account/hooks/useMe";
import { queryKeys } from "@/shared/api/queryKeys";

import { useInbox } from "./useInbox";

/**
 * Skrzynka tej osoby, która otworzyła okno. W drugim oknie mógł się zalogować ktoś inny, więc każde
 * odświeżenie pyta też o osobę, a bez pewnej odpowiedzi nie ma wiadomości. Ramę wczytuje wtedy od
 * nowa `useSamePerson`.
 */
export function useOwnInbox() {
  const client = useQueryClient();
  const me = useMe();
  const inbox = useInbox();
  const [reader] = useState(me.data?.id);
  const isOther = reader !== undefined && reader !== me.data?.id;
  const isChecking = me.isFetching || inbox.isPending || isOther;
  return {
    isChecking,
    isFetching: inbox.isFetching,
    error: me.error ?? inbox.error,
    messages: isChecking || me.isError ? undefined : inbox.data?.items,
    refresh: () =>
      Promise.all([
        // why: `exact`, bo pod tym kluczem leżą też ustawienia osoby.
        client.invalidateQueries({ queryKey: queryKeys.me, exact: true }),
        client.invalidateQueries({ queryKey: queryKeys.inbox }),
      ]),
  };
}
