import { type MouseEvent, useEffect, useRef } from "react";

const MOMENT = 500;

/**
 * Drugie kliknięcie z podwójnego trafiłoby w to, co właśnie wskoczyło pod palec: w następne zadanie
 * albo w następny etap. Przez chwilę po zmianie kolejki nic się więc nie klika.
 */
export function useSteadyClicks(items: unknown) {
  const last = useRef({ items, at: 0 });
  useEffect(() => {
    if (last.current.items !== items) last.current = { items, at: Date.now() };
  }, [items]);
  return (event: MouseEvent) => {
    if (Date.now() - last.current.at > MOMENT) return;
    event.preventDefault();
    event.stopPropagation();
  };
}
