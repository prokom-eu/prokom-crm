import type { components } from "@/shared/api/schema";

export const REASONS: Record<components["schemas"]["ReasonsEnum"], string> = {
  NIP: "ten sam NIP",
  PHONE: "ten sam telefon",
  EMAIL: "ten sam e-mail",
  NAME: "podobna nazwa",
};

export const duplicateTexts = {
  title: "Podwójne karty",
  lead: "System wskazuje podobne karty. Decyduje człowiek.",
  loading: "Szukam podobnych kart",
  heading: "Ta sama firma na dwóch kartach?",
  reasons: (reasons: string) => `Zgadza się: ${reasons}. Wybierz, które dane zostają.`,
  first: "Pierwsza karta",
  second: "Druga karta",
  field: "Pole",
  empty: "brak",
  both: "zostaje z obu kart",
  onlyFirst: "zostaje z pierwszej, a gdy jej brak, z drugiej",
  phones: "Telefony",
  emails: "E-maile",
  addresses: "Adresy",
  same: "To ta sama, połącz karty",
  separate: "To dwaj różni klienci",
  later: "Zdecyduję później",
  merged: "Karty połączone",
  dismissed: "Zapisane: to dwaj różni klienci",
  what: {
    title: "Co się połączy",
    text: "Ludzie, adresy i obie historie trafią na pierwszą kartę. Połączenie cofniesz do następnej zmiany na niej.",
  },
  queue: { title: "W kolejce", check: "Sprawdź" },
  doneTitle: "Nie ma podwójnych kart",
  doneText: "Gdy znajdą się dwie podobne, zobaczysz je tutaj i przy zapisie nowego klienta.",
  leftTitle: "Reszta czeka na później",
  leftText: "Te karty zostają na liście, dopóki ktoś nie zdecyduje.",
  again: "Pokaż od początku",
  back: "Wróć do klientów",
} as const;
