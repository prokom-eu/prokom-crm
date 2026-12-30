/** Jedno miejsce na klucze TanStack Query, żeby odświeżanie danych trafiało we właściwe zapytania. */
export const queryKeys = {
  bundles: ["catalog", "bundles"],
  /** Etapy i powody nie zmieniają się razem ze sprawami. */
  caseChoices: ["case-choices"],
  /** Wszystko o sprawach naraz. */
  cases: ["cases"],
  caseSearch: (asked: object) => ["cases", "search", asked],
  /** Wszystko z katalogu naraz. */
  catalog: ["catalog"],
  customer: (id: string) => ["customers", "card", id],
  /** Wszystko o klientach naraz. */
  customers: ["customers"],
  customerOwners: ["customers", "owners"],
  customerSearch: (asked: object) => ["customers", "search", asked],
  customerTimeline: (id: string) => ["customers", "timeline", id],
  duplicates: (customer?: string) => ["customers", "duplicates", customer],
  enrollment: ["auth", "enrollment"],
  me: ["me"],
  menu: ["menu"],
  passkeys: ["me", "passkeys"],
  preferences: ["me", "preferences"],
  product: (id: string) => ["catalog", "product", id],
  products: (text: string) => ["catalog", "products", text],
  services: ["catalog", "services"],
} as const;
