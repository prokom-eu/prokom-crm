import type { components } from "@/shared/api/schema";

type Schemas = components["schemas"];

export const KINDS: Record<Schemas["CustomerKind"], string> = {
  COMPANY: "Firma",
  INSTITUTION: "Instytucja",
  PERSON: "Osoba prywatna",
};

/** Skąd o nas wie. */
export const SOURCES: Record<Schemas["CustomerSource"], string> = {
  REFERRAL: "Polecenie",
  WEBSITE: "Strona",
  PHONE: "Telefon",
  SHOP: "Sklep",
  IMPORT: "Z Subiekta",
  UNKNOWN: "Nie wiemy",
};

export const texts = {
  list: {
    title: "Klienci",
    lead: "Jedna karta na firmę i osobę: ludzie, adresy, zgody i to, co się działo.",
    search: "Nazwa, NIP, telefon albo e-mail",
    filter: "Kogo pokazać",
    loading: "Wczytuję klientów",
    more: "Pokaż następnych",
    add: "Nowy klient",
    emptyTitle: "Nie ma jeszcze klientów",
    emptyText: "Dodaj pierwszego. Wystarczy nazwa i osoba, z którą rozmawiasz.",
    emptyForOthers: "Gdy ktoś z Twojej linii doda klienta, zobaczysz go tutaj.",
    emptyFilter: "W tym widoku nikogo nie ma.",
    shown: (count: number) => `Widać klientów: ${String(count)}`,
    nothingFound: (text: string) => `Nie ma klienta „${text}”. Sprawdź pisownię albo wpisz mniej.`,
  },
  filters: {
    ALL: "Wszyscy",
    COMPANY: "Firmy",
    INSTITUTION: "Instytucje",
    PERSON: "Osoby prywatne",
    MINE: "Moi klienci",
  },
  columns: { name: "Klient", kind: "Rodzaj", lines: "Linie", owner: "Opiekun" },
  pairs: {
    title: "Podwójne karty",
    text: "Kilka kart wygląda na tego samego klienta. Sprawdź je i zdecyduj.",
    textForOne: "Jest druga karta, która wygląda na tego samego klienta.",
    open: "Sprawdź karty",
  },
  add: {
    title: "Nowy klient",
    lead: "Jedna karta dla całej firmy, bez dopisywania tego samego dwa razy.",
    back: "Wróć do klientów",
    who: "Kto to jest",
    whoText: "NIP sprawdzimy przy zapisie. Osoba prywatna go nie potrzebuje.",
    person: "Z kim rozmawiamy",
    personText: "Jedna osoba wystarczy, kolejne dodasz na karcie.",
    care: "Kto się nim zajmie",
    careText: "Opiekun zobaczy kartę od razu.",
    submit: "Dodaj klienta",
    after: "Jeśli taka karta już jest, zapytamy po zapisie.",
    done: "Klient dodany",
    preview: "Podgląd karty",
    contact: "Osoba",
    nameless: "Nazwa klienta",
    none: "jeszcze nie wiadomo",
  },
  fields: {
    kind: "Rodzaj",
    nip: "NIP",
    name: "Nazwa",
    personName: "Imię i nazwisko",
    shortName: "Nazwa skrócona",
    regon: "REGON",
    howToTalk: "Jak z nim rozmawiać",
    howToTalkHint: "Kiedy dzwonić, kto decyduje. Klient nigdy tego nie widzi.",
    firstName: "Imię",
    lastName: "Nazwisko",
    role: "Kim jest",
    roleHint: "Na przykład: właścicielka",
    phone: "Telefon",
    email: "E-mail",
    isMain: "Główna osoba",
    mainHint: "Do kogo dzwonimy najpierw",
    owner: "Opiekun",
    lines: "Czego dotyczy",
    source: "Skąd o nas wie",
    addressKind: "Rodzaj adresu",
    street: "Ulica i numer",
    postalCode: "Kod pocztowy",
    city: "Miejscowość",
  },
} as const;
