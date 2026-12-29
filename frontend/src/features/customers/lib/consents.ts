import { formatPhone } from "@/shared/format";

import type { Consent, Person } from "../api";
import { CHANNELS } from "../cardTexts";
import { choicesOf } from "./customers";

type Channel = Consent["channel"];

/** Numer albo adres, którego dotyczy zgoda. */
export const givenFor = (person: Person, channel: Channel) =>
  channel === "EMAIL" ? person.email : person.phone;

/** Tylko to, na co osoba ma numer albo adres. Zgodę w Strefie klient daje sam. */
export const channelsOf = (person: Person) =>
  choicesOf(CHANNELS)
    .filter(({ value }) => value !== "PORTAL" && givenFor(person, value))
    .map(({ value, label }) => ({
      value,
      label: `${label}: ${formatPhone(givenFor(person, value))}`,
    }));

/** Dzień z pola daty jako chwila. Dziś to teraz, bo zgody z przyszłości serwer nie przyjmie. */
export const momentOf = (day: string, today: string, now: string) =>
  day === today ? now : new Date(`${day}T12:00:00`).toISOString();
