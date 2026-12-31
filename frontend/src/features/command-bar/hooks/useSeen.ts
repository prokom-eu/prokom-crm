import { useSettled } from "@/shared/useSettled";

import { type Entry, isOrder, keyOf } from "../lib/find";

const LOOK_MS = 300;
const useSteady = (shown: string | undefined) => useSettled(shown, LOOK_MS) === shown;

/**
 * Czy tę pozycję wolno wykonać. Propozycja może się pojawić tuż przed Enterem albo wskoczyć pod
 * palec, a zapisać wolno tylko tę, którą dało się zobaczyć (docs/22 §1).
 */
export function useSeen(entries: Entry[], chosen: Entry | undefined) {
  const isChosenSteady = useSteady(chosen && keyOf(chosen));
  const areOrdersSteady = useSteady(entries.filter(isOrder).map(keyOf).join());
  return {
    mayEnter: (entry: Entry) => !isOrder(entry) || isChosenSteady,
    mayTap: (entry: Entry) => !isOrder(entry) || areOrdersSteady,
  };
}
