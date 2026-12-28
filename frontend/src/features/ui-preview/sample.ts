/**
 * Zmyślone dane, celowo długie: na nich sprawdzamy, czy nic nie wychodzi poza kartę.
 * Traktuj je jak treść publiczną: trafiają do plików aplikacji, także tam, gdzie strona daje 404.
 */
export const LONG_NAME = "Gospodarstwo Agroturystyczne i Karczma Watra Wiśniewska-Kowalczyk sp. k.";
export const LONG_AMOUNT = "1287300.50";
const LONG_WORD = "Przedsiębiorstwo-Wielobranżowe-Dziewięćdziesięciokilkuosobowe";

export interface SampleOffer {
  id: string;
  number: string;
  client: string;
  sentAt: string;
  gross: string;
  state: "accepted" | "waiting" | "expired";
}

export const offers: SampleOffer[] = [
  {
    id: "1",
    number: "OF/2026/0142",
    client: LONG_NAME,
    sentAt: "2026-10-09T07:15:00Z",
    gross: LONG_AMOUNT,
    state: "waiting",
  },
  {
    id: "2",
    number: "OF/2026/0141",
    client: "Pensjonat Pod Lipami",
    sentAt: "2026-10-08T12:40:00Z",
    gross: "8420.00",
    state: "accepted",
  },
  {
    id: "3",
    number: "OF/2026/0139",
    client: LONG_WORD,
    sentAt: "2026-10-01T06:05:00Z",
    gross: "615.00",
    state: "expired",
  },
];
