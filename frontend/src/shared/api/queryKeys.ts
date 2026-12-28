/** Jedno miejsce na klucze TanStack Query, żeby odświeżanie danych trafiało we właściwe zapytania. */
export const queryKeys = {
  health: ["health"],
  preferences: ["me", "preferences"],
} as const;
