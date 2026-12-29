import { useCallback, useRef } from "react";

/**
 * Klucz jednego kliknięcia. Ponowienie tej samej treści po kłopocie z siecią ma ten sam klucz,
 * więc serwer nie zapisze jej dwa razy.
 */
export function useRequestKey(): (content: string) => string {
  const last = useRef({ content: "", key: "" });
  return useCallback((content) => {
    if (content !== last.current.content || !last.current.key)
      last.current = { content, key: crypto.randomUUID() };
    return last.current.key;
  }, []);
}
