import { useSettled } from "@/shared/useSettled";

const LOOK_MS = 300;

/**
 * Czy wybrana pozycja jest na ekranie dość długo. Propozycja może się pojawić tuż przed Enterem,
 * a zapisać wolno tylko tę, którą dało się zobaczyć (docs/22 §1).
 */
export const useSeen = (shown: string | undefined) => useSettled(shown, LOOK_MS) === shown;
