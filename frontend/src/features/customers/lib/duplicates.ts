import { formatPhone } from "@/shared/format";

import type { Customer, Takeable } from "../api";
import { duplicateTexts } from "../duplicateTexts";
import { KINDS, texts } from "../texts";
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
  { field: "how_to_talk", label: fields.howToTalk, value: ({ how_to_talk }) => how_to_talk },
  { field: "owner_id", label: fields.owner, value: ({ owner_name }) => owner_name },
];

export const choicesFor = (first: Customer, second: Customer) =>
  CHOICES.filter(({ value }) => value(first) || value(second));

/** Puste pole pierwszej karty serwer i tak uzupełnia z drugiej, więc ekran pokazuje to od razu. */
export const takenAtStart = (first: Customer, second: Customer) =>
  CHOICES.filter(({ value }) => !value(first) && value(second)).map(({ field }) => field);

export const KEPT = [
  {
    label: duplicateTexts.phones,
    value: ({ people }: Customer) =>
      people
        .map(({ phone }) => formatPhone(phone))
        .filter(Boolean)
        .join(", "),
  },
  {
    label: duplicateTexts.addresses,
    value: ({ addresses }: Customer) => addresses.map(addressLine).join("; "),
  },
];
