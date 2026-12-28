import { useSyncExternalStore } from "react";

const never = () => () => undefined;

/** `false` w stronie z serwera, `true`, gdy przejęły ją skrypty i kliknięcia działają. */
export function useIsReady(): boolean {
  return useSyncExternalStore(
    never,
    () => true,
    () => false,
  );
}
