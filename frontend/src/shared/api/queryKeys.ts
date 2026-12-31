/** Jedno miejsce na klucze TanStack Query, żeby odświeżanie danych trafiało we właściwe zapytania. */
export const queryKeys = {
  bundles: ["catalog", "bundles"],
  /** Etapy i powody nie zmieniają się razem ze sprawami. */
  caseChoices: ["case-choices"],
  /** Zapisane widoki: zapis sprawy ich nie zmienia. */
  caseViews: ["case-views"],
  myWork: ["cases", "my-work"],
  caseComments: (id: string) => ["cases", "comments", id],
  caseOwners: ["case-owners"],
  caseWork: (id: string) => ["cases", "work", id],
  caseOne: (id: string) => ["cases", "card", id],
  /** Wszystko o sprawach naraz, razem z zadaniami i komentarzami przy nich. */
  cases: ["cases"],
  caseSearch: (asked: object) => ["cases", "search", asked],
  /** Wszystko z katalogu naraz. */
  catalog: ["catalog"],
  /** Kolejka dnia zmienia się razem ze sprawami i zadaniami. */
  day: ["cases", "day"],
  dayOf: (whose: string) => ["cases", "day", whose],
  dayPeople: ["day-people"],
  command: (text: string) => ["command", text],
  customer: (id: string) => ["customers", "card", id],
  /** Wszystko o klientach naraz. */
  customers: ["customers"],
  customerOwners: ["customers", "owners"],
  customerSearch: (asked: object) => ["customers", "search", asked],
  customerTimeline: (id: string) => ["customers", "timeline", id],
  /** Szkice „Do uzupełnienia”. */
  drafts: ["drafts"],
  draftFound: (id: string) => ["drafts", "found", id],
  draftsForgotten: ["drafts", "forgotten"],
  draftHolders: ["draft-holders"],
  duplicates: (customer?: string) => ["customers", "duplicates", customer],
  enrollment: ["auth", "enrollment"],
  inbox: ["notifications"],
  me: ["me"],
  menu: ["menu"],
  passkeys: ["me", "passkeys"],
  preferences: ["me", "preferences"],
  product: (id: string) => ["catalog", "product", id],
  products: (text: string) => ["catalog", "products", text],
  reminderHour: ["reminder-hour"],
  search: (text: string) => ["search", text],
  services: ["catalog", "services"],
} as const;
