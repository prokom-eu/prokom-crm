import { useEffect, useRef } from "react";

import { useMe } from "@/features/account/hooks/useMe";
import { START } from "@/features/auth/lib/addresses";
import { leaveTo } from "@/shared/navigation";

/**
 * Pilnuje, żeby otwarta karta należała do jednej osoby. Gdy w drugiej karcie zaloguje się ktoś
 * inny, ta wczytuje się od nowa, zamiast mieszać dane dwóch osób.
 */
export function useSamePerson() {
  const { data: me } = useMe();
  const first = useRef<string>(undefined);
  useEffect(() => {
    if (!me) return;
    first.current ??= me.id;
    if (first.current !== me.id) leaveTo(START);
  }, [me]);
  return me;
}
