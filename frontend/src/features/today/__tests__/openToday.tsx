import { CHOICES, HOTEL } from "@/features/cases/__tests__/openCases";
import { open } from "@/features/customers/__tests__/openCustomers";
import { ME } from "@/features/shell/__tests__/openShell";

import type { Day, DayItem } from "../api";
import { TodayScreen } from "../components/TodayScreen";

export const [TODAY, COMPANY, PEOPLE] = ["GET today", "GET today/company", "GET today/people"];
/** Czwartek 14.01.2027, 10:00 w Polsce. */
export const NOW = new Date("2027-01-14T09:00:00Z");

/** Sprawa z klientem, który czeka na pierwszą odpowiedź do 11:30. */
export const CASE: DayItem = {
  kind: "CASE",
  id: "c1",
  title: HOTEL.title,
  step: "",
  situation: "ANSWER",
  until: "2027-01-14T10:30:00Z",
  needs_reaction: false,
  person_id: ME.id,
  person_name: "Paulina Próbna",
  customer: { id: "k1", name: "Pensjonat Zmyślony" },
  has_hidden_customer: false,
  phone: "+48600000000",
  case: { id: "c1", number: "S/2027/00001", title: HOTEL.title },
  progress: { version: 3, line: "BIZNES", kind: "SALE", stage_id: "b1", is_answered: false },
};
export const FREE: DayItem = {
  ...CASE,
  id: "c2",
  title: "Kasa do budki z goframi",
  person_id: null,
  person_name: "",
  customer: null,
  phone: "",
  case: { id: "c2", number: "S/2027/00002", title: "Kasa do budki z goframi" },
};
export const ANSWERED: DayItem = {
  ...CASE,
  situation: "LATE",
  step: "Wyślij pytania o zakres",
  until: "2027-01-13T09:00:00Z",
  progress: { version: 3, line: "BIZNES", kind: "SALE", stage_id: "b1", is_answered: true },
};
export const TASK: DayItem = {
  ...FREE,
  kind: "TASK",
  id: "t1",
  title: "Zamówić anteny",
  situation: "TODAY",
  until: "2027-01-14T15:00:00Z",
  person_id: ME.id,
  person_name: "Paulina Próbna",
  case: null,
  progress: null,
};
export const PROMISE: DayItem = {
  ...TASK,
  kind: "PROMISE",
  id: "p1",
  title: "Oddzwonię w środę",
  situation: "LATE",
  until: "2027-01-13T09:00:00Z",
  needs_reaction: true,
};
export const DRAFT: DayItem = {
  ...TASK,
  kind: "DRAFT",
  id: "d1",
  title: "Pan od kamer dzwoni trzeci raz",
  situation: "DRAFT",
  until: "2027-01-14T08:10:00Z",
  needs_reaction: true,
};
export const LATER: DayItem = {
  ...TASK,
  id: "t9",
  title: "Oddać laptop",
  situation: "TOMORROW",
  until: "2027-01-15T09:00:00Z",
};
const QUIET = { answers: 0, promises: 0, drafts: 0 };

export const day = (items: DayItem[], more: Partial<Day> = {}): Day => ({
  items,
  reaction: QUIET,
  done: [],
  left_alone: [],
  has_more: false,
  ...more,
});
export const SELLER = ["today.view", "cases.edit", "tasks.edit"];
export const OWNER = [...SELLER, "today.oversee"];

export const openToday = (answers: Parameters<typeof open>[1], permissions = SELLER) =>
  open(<TodayScreen />, { "GET cases/choices": CHOICES, ...answers }, permissions);
