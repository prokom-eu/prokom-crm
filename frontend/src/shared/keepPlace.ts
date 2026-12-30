import { useLayoutEffect } from "react";

/** Pierwszy nagłówek w tym miejscu dostaje fokus. */
export function focusHeading(place: Element | null | undefined): boolean {
  const heading = place?.querySelector<HTMLElement>("h1, h2");
  if (!heading) return false;
  heading.tabIndex = -1;
  heading.focus();
  return true;
}

/**
 * Gdy przycisk znika razem z fokusem, np. po „Zrobione”, fokus idzie do najbliższego nagłówka.
 * Bez tego klawiatura i czytnik ekranu zaczynałyby od początku strony.
 */
export function useKeepPlace() {
  useLayoutEffect(
    () => () => {
      const left = document.activeElement;
      const around: Element[] = [];
      const screen = left?.closest("main");
      for (let one = left; one && screen?.contains(one); one = one.parentElement) around.push(one);
      // why: teraz przycisk jeszcze jest na stronie, a znika zaraz po tym sprzątaniu.
      queueMicrotask(() => {
        if (left?.isConnected || document.activeElement !== document.body) return;
        around.filter((one) => one.isConnected).some(focusHeading);
      });
    },
    [],
  );
}
