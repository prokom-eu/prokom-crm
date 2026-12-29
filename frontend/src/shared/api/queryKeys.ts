/** Jedno miejsce na klucze TanStack Query, żeby odświeżanie danych trafiało we właściwe zapytania. */
export const queryKeys = {
  enrollment: ["auth", "enrollment"],
  me: ["me"],
  menu: ["menu"],
  passkeys: ["me", "passkeys"],
  preferences: ["me", "preferences"],
} as const;
