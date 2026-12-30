import type { components } from "@/shared/api/schema";

type Schemas = components["schemas"];

export const CHANNELS: Record<Schemas["ChannelEnum"], string> = {
  EMAIL: "E-mail",
  SMS: "SMS",
  PHONE: "Telefon",
  PORTAL: "Strefa",
};
export const PURPOSES: Record<Schemas["PurposeEnum"], string> = {
  REMINDERS: "Przypomnienia",
  ADVERTISING: "Reklamy",
};
export const CONSENT_SOURCES: Record<Schemas["ConsentSource"], string> = {
  IN_PERSON: "Osobiście",
  BY_PHONE: "Przez telefon",
  IN_WRITING: "Na piśmie",
  BY_EMAIL: "Mailem",
  WEBSITE: "Na stronie",
  PORTAL: "W Strefie",
};
export const ADDRESS_KINDS: Record<Schemas["AddressKind"], string> = {
  HEADQUARTERS: "Siedziba",
  DELIVERY: "Dostawa",
  INSTALLATION: "Montaż",
};

export const cardTexts = {
  back: "Wróć do klientów",
  loading: "Wczytuję kartę klienta",
  owner: (name: string) => `Opiekun: ${name}`,
  call: (name: string) => `Zadzwoń: ${name}`,
  write: (name: string) => `Napisz: ${name}`,
  archived: "Karta w archiwum",
  talk: { title: "Jak z nim rozmawiać", none: "Nikt jeszcze nie zapisał, jak z nim rozmawiać." },
  data: { title: "Dane", referredBy: "Kto polecił", payer: "Płatnik" },
  edit: {
    open: "Popraw dane",
    title: "Popraw dane klienta",
    submit: "Zapisz",
    done: "Dane zapisane",
  },
  owners: {
    open: "Zmień opiekuna",
    title: "Kto się nim zajmie",
    loading: "Wczytuję listę osób",
    submit: "Zmień",
    done: "Opiekun zmieniony",
  },
  archive: {
    open: "Do archiwum",
    title: "Przenieść kartę do archiwum?",
    text: "Zniknie z listy klientów. Historia zostaje.",
    submit: "Przenieś do archiwum",
    done: "Karta jest w archiwum",
  },
  merge: {
    title: (name: string) => `Połączono z kartą „${name}”`,
    text: "Cofniesz to do następnej zmiany na tej karcie.",
    open: "Cofnij połączenie",
    ask: "Rozdzielić karty?",
    askText: "Obie karty wrócą do stanu sprzed połączenia.",
    submit: "Rozdziel karty",
    done: "Karty są znowu osobno",
  },
  people: {
    title: "Ludzie",
    none: "Nie ma jeszcze nikogo, z kim rozmawiamy.",
    main: "główna osoba",
    nameless: "Bez nazwiska",
    add: { open: "Dodaj osobę", title: "Nowa osoba", submit: "Dodaj", done: "Osoba dodana" },
    change: { open: "Popraw", title: "Popraw dane osoby", submit: "Zapisz", done: "Dane zapisane" },
  },
  consents: {
    title: "Zgody",
    none: "Brak zgód na przypomnienia i reklamy.",
    proof: (source: string, version: string) => `${source}, treść ${version}`,
    chooseSource: "Wybierz, jak się zgodził.",
    choosePurpose: "Wybierz, w jakiej sprawie.",
    endsWithChange: "Zmiana kończy zgody na ten numer albo adres. Zapytaj o nowe.",
    since: (date: string) => `od ${date}`,
    withdrawn: (date: string) => `cofnięta ${date}`,
    otherAddress: (date: string) => `skończyła się ${date}, bo zmienił się numer albo adres`,
    add: {
      open: "Zapisz zgodę",
      title: "Zapisz zgodę",
      text: "Zgoda dotyczy jednego numeru albo adresu. Podanie adresu do oferty nie jest zgodą.",
      submit: "Zapisz zgodę",
      done: "Zgoda zapisana",
    },
    withdraw: {
      open: "Cofnij",
      title: "Cofnąć zgodę?",
      text: "Wpis zostaje z datą cofnięcia. Nowa zgoda to nowy wpis.",
      submit: "Cofnij zgodę",
      done: "Zgoda cofnięta",
    },
    channel: "Jak możemy się odzywać",
    purpose: "W jakiej sprawie",
    source: "Jak się zgodził",
    version: "Wersja treści zgody",
    versionHint: "Na przykład: 2027-01",
    day: "Kiedy",
  },
  addresses: {
    title: "Adresy",
    none: "Nie ma jeszcze adresu.",
    add: { open: "Dodaj adres", title: "Nowy adres", submit: "Dodaj", done: "Adres dodany" },
    change: { open: "Popraw", title: "Popraw adres", submit: "Zapisz", done: "Adres zapisany" },
    remove: {
      open: "Usuń",
      title: "Usunąć adres?",
      submit: "Usuń adres",
      done: "Adres usunięty",
    },
  },
} as const;
