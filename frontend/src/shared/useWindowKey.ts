import { useEffect, useEffectEvent } from "react";

/** Skrót klawiszowy, który działa niezależnie od tego, gdzie jest fokus. */
export function useWindowKey(onKey: (event: KeyboardEvent) => void) {
  const handle = useEffectEvent(onKey);
  useEffect(() => {
    const listener = (event: KeyboardEvent) => {
      handle(event);
    };
    window.addEventListener("keydown", listener);
    return () => {
      window.removeEventListener("keydown", listener);
    };
  }, []);
}
