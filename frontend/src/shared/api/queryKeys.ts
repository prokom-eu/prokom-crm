/** Jedno miejsce na klucze TanStack Query, żeby odświeżanie danych trafiało we właściwe zapytania. */
export const queryKeys = {
  enrollment: ["auth", "enrollment"],
  health: ["health"],
  me: ["me"],
  passkeys: ["me", "passkeys"],
  preferences: ["me", "preferences"],
} as const;
