import { useSyncExternalStore } from "react";

/** Zastępuje `next/navigation`: hook widzi `history.replaceState`, tak jak w aplikacji. */
const listeners = new Set<() => void>();
const replace = window.history.replaceState.bind(window.history);
window.history.replaceState = (...change) => {
  replace(...change);
  listeners.forEach((listener) => {
    listener();
  });
};
const subscribe = (listener: () => void) => {
  listeners.add(listener);
  return () => listeners.delete(listener);
};
export const useSearchParams = () =>
  new URLSearchParams(useSyncExternalStore(subscribe, () => window.location.search));
export const goTo = (address: string) => {
  window.history.replaceState(null, "", address);
};
