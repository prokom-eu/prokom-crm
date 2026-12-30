/** Jedno miejsce na klucze TanStack Query, żeby odświeżanie danych trafiało we właściwe zapytania. */
export const queryKeys = {
  bundles: ["catalog", "bundles"],
  /** Wszystko z katalogu naraz. */
  catalog: ["catalog"],
  enrollment: ["auth", "enrollment"],
  me: ["me"],
  menu: ["menu"],
  passkeys: ["me", "passkeys"],
  preferences: ["me", "preferences"],
  product: (id: string) => ["catalog", "product", id],
  products: (text: string) => ["catalog", "products", text],
  services: ["catalog", "services"],
} as const;
