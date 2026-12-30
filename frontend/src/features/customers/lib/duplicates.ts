import { formatPhone } from "@/shared/format";

import type { Customer, Takeable } from "../api";
import { cardTexts } from "../cardTexts";
import { duplicateTexts } from "../duplicateTexts";
import { KINDS, SOURCES, texts } from "../texts";
import { addressLine } from "./customers";

const { fields } = texts;

export interface Choice {
  field: Takeable;
  label: string;
  value: (customer: Customer) => string;
}

/** Pola, z których człowiek wybiera jedno. Ludzie i adresy zostają z obu kart. */
const CHOICES: Choice[] = [
  { field: "name", label: fields.name, value: ({ name }) => name },
  { field: "short_name", label: fields.shortName, value: ({ short_name }) => short_name },
  { field: "kind", label: fields.kind, value: ({ kind }) => KINDS[kind] },
  { field: "nip", label: fields.nip, value: ({ nip }) => nip },
  { field: "regon", label: fields.regon, value: ({ regon }) => regon },
  {
    field: "source",
    label: fields.source,
    // „Nie wiemy” to brak odpowiedzi, więc ustępuje każdej innej.
    value: ({ source }) => (source === "UNKNOWN" ? "" : SOURCES[source]),
  },
  { field: "how_to_talk", label: fields.howToTalk, value: ({ how_to_talk }) => how_to_talk },
  { field: "owner_id", label: fields.owner, value: ({ owner_name }) => owner_name },
];

export const choicesFor = (first: Customer, second: Customer) =>
  CHOICES.filter(({ value }) => value(first) || value(second));

export type Picked = Partial<Record<Takeable, "first" | "second">>;

/** Pola z drugiej karty. Puste pole pierwszej serwer i tak uzupełnia, więc widać to od razu. */
export const takenOf = (first: Customer, second: Customer, picked: Picked) =>
  CHOICES.filter(
    ({ field, value }) => value(second) && (!value(first) || picked[field] === "second"),
  ).map(({ field }) => field);

const joined = (texts: string[], separator = ", ") => texts.filter(Boolean).join(separator);

export const KEPT = [
  {
    label: duplicateTexts.phones,
    value: ({ people }: Customer) => joined(people.map(({ phone }) => formatPhone(phone))),
  },
  {
    label: duplicateTexts.emails,
    value: ({ people }: Customer) => joined(people.map(({ email }) => email)),
  },
  {
    label: duplicateTexts.addresses,
    value: ({ addresses }: Customer) => joined(addresses.map(addressLine), "; "),
  },
];

const POINTED = [
  { label: cardTexts.data.referredBy, value: ({ referred_by }: Customer) => referred_by?.name },
  { label: cardTexts.data.payer, value: ({ payer }: Customer) => payer?.name },
];

/** Gdy obie karty wskazują kogoś innego, zostaje pierwsza. Człowiek ma to zobaczyć przed decyzją. */
export const pointedOf = (first: Customer, second: Customer) =>
  POINTED.map(({ label, value }) => ({ label, first: value(first), second: value(second) })).filter(
    (one) => one.first ?? one.second,
  );
