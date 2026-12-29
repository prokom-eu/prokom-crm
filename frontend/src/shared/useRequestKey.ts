import { useMemo, useRef } from "react";

/**
 * Klucz jednej czynności. Ponowienie tej samej treści po kłopocie z siecią ma ten sam klucz,
 * więc serwer nie zapisze jej dwa razy. Po udanym zapisie `forget`, bo ta sama treść wysłana
 * później to już nowa czynność.
 */
export function useRequestKey() {
  const last = useRef({ content: "", key: "" });
  return useMemo(
    () => ({
      keyOf: (content: string) => {
        if (content !== last.current.content || !last.current.key)
          last.current = { content, key: crypto.randomUUID() };
        return last.current.key;
      },
      forget: () => {
        last.current = { content: "", key: "" };
      },
    }),
    [],
  );
}
