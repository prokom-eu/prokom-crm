/** Nagłówek, w którym `proxy.ts` podaje układowi strony jej adres. */
export const PAGE_ADDRESS = "x-panel-address";

/**
 * Pełne wczytanie strony. Używaj przy każdej zmianie osoby (logowanie, wylogowanie, koniec sesji):
 * czyści dane poprzedniej osoby z pamięci przeglądarki, a serwer czyta wygląd nowej.
 */
export function leaveTo(address: string): void {
  window.location.assign(address);
}
