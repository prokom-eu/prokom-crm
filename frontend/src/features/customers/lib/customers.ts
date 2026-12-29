import { type Line, LINES } from "@/shared/lines";

import type { Address, Customer, Person, Search } from "../api";
import { KINDS, SOURCES, texts } from "../texts";

export const customerAddress = (id: string) => `/klienci/${id}`;
export const NEW_CUSTOMER = "/klienci/nowy";
export const DUPLICATES = "/klienci/podwojne";

/** „KW” dla „Karczma Watra”. */
export const initialsOf = (name: string) =>
  name
    .split(/\s+/)
    .slice(0, 2)
    .map((word) => word.charAt(0).toUpperCase())
    .join("");

export const personName = ({ first_name, last_name }: Pick<Person, "first_name" | "last_name">) =>
  `${first_name} ${last_name}`.trim();

/** Adres może mieć znaki, które w linku dopisałyby ukrytego odbiorcę. */
export function mailtoOf(email: string) {
  const at = email.lastIndexOf("@");
  const [name, domain] = [email.slice(0, at), email.slice(at + 1)].map(encodeURIComponent);
  return `mailto:${name ?? ""}@${domain ?? ""}`;
}

/** Karta i jej wersja z ekranu: serwer odmawia, gdy ktoś zmienił ją w międzyczasie. */
export const onScreen = ({ id, version }: Customer) => ({ customer_id: id, version });

export const addressLine = ({ street, postal_code, city }: Address) =>
  [street, `${postal_code} ${city}`.trim()].filter(Boolean).join(", ");

export const linesOf = (lines: Line[]) => lines.map((line) => LINES[line]).join(", ");

export const choicesOf = <Value extends string>(names: Record<Value, string>) =>
  (Object.entries(names) as [Value, string][]).map(([value, label]) => ({ value, label }));

export const LINE_CHOICES = choicesOf(LINES);
export const KIND_CHOICES = choicesOf(KINDS);
/** Import wpisuje swoje źródło sam. */
export const SOURCE_CHOICES = choicesOf(SOURCES).filter(({ value }) => value !== "IMPORT");

export type Filter = keyof typeof texts.filters;
export const FILTER_CHOICES = choicesOf<Filter>(texts.filters);

export function searchOf(filter: Filter, text: string, me: string): Search {
  const asked = text ? { text } : {};
  if (filter === "ALL") return asked;
  if (filter === "ARCHIVED") return { ...asked, state: filter };
  return filter === "MINE" ? { ...asked, owner_id: me } : { ...asked, kind: filter };
}
