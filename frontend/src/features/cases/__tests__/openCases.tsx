import { act, fireEvent, screen } from "@testing-library/react";

import { refuse } from "@/features/auth/__tests__/fakeApi";
import { open as openWith } from "@/features/customers/__tests__/openCustomers";
import { ME } from "@/features/shell/__tests__/openShell";

import type { CaseRow, Choices } from "../api";
import { CasesScreen } from "../components/CasesScreen";

export { button, fill, press } from "@/features/catalog/__tests__/openProducts";

const gate = (rule: string, message: string, is_confirmed_by_person: boolean) => ({
  rule,
  message,
  is_confirmed_by_person,
});
const stage = (id: string, name: string, gates: object[] = [], is_final = false) => ({
  id,
  name,
  is_final,
  gates,
});
export const NIP = gate("HAS_NIP", "Dodaj NIP klienta", false);
export const ACCEPTED = gate("HAS_ACCEPTED_OFFER", "Poczekaj, aż klient zaakceptuje ofertę", true);
export const DATE = gate("HAS_AGREED_DATE", "Ustal termin z klientem", true);
export const CHOICES = {
  processes: [
    {
      line: "BIZNES",
      kind: "SALE",
      name: "Biznes: sprzedaż",
      stages: [
        stage("b1", "zapytanie"),
        stage("b2", "oferta", [NIP]),
        stage("b3", "wdrożenie", [ACCEPTED, DATE]),
      ],
    },
    {
      line: "SOFTWARE",
      kind: "SALE",
      name: "Software: sprzedaż",
      stages: [stage("s1", "zapytanie"), stage("s2", "wycena")],
    },
  ],
  reasons: [],
} as unknown as Choices;

export const HOTEL: CaseRow = {
  id: "c1",
  version: 3,
  number: "S/2026/00001",
  title: "Zasięg w nowym skrzydle",
  line: "BIZNES",
  kind: "SALE",
  stage_id: "b1",
  state: "OPEN",
  customer: { id: "k1", name: "Pensjonat Zmyślony" },
  owner_id: ME.id,
  owner_name: "Paulina Próbna",
  next_step: "Wyślij pytania o zakres",
  next_step_at: "2099-01-05T11:00:00Z",
  answer_by: "2099-01-05T11:00:00Z",
  answered_at: null,
  estimated_net: "4200.50",
};
export const FREE: CaseRow = {
  ...HOTEL,
  id: "c2",
  number: "S/2026/00002",
  title: "Kasa do budki z goframi",
  customer: null,
  owner_id: null,
  owner_name: "",
  next_step: "",
  next_step_at: null,
  estimated_net: null,
};
export const page = (rows: CaseRow[], has_more = false) => ({ rows, has_more });
export const SEARCH = "POST cases/search";
export const VIEWS = "GET cases/views";
export const MOVE = "PUT cases/c1/stage";
export const SELLER = ["cases.view", "cases.edit", "customers.view"];
export const missing = (...gates: { rule: string; message: string }[]) =>
  refuse(409, "case_gate_closed", {
    missing: gates.map(({ rule, message }) => ({ rule, message })),
  });

type Answers = Parameters<typeof openWith>[1];
export const openCases = (answers: Answers, permissions = SELLER) =>
  openWith(
    <CasesScreen />,
    { "GET cases/choices": CHOICES, [VIEWS]: { views: [] }, ...answers },
    permissions,
  );

/** Czas na zapis, którego ma nie być: bez niego test nie zauważyłby, że jednak poszedł. */
export const idle = () => act(() => new Promise((resolve) => setTimeout(resolve, 50)));

/** Kolumna tablicy po nazwie etapu. */
export const column = async (name: string) => screen.findByRole("group", { name });

const cardOf = (title: string) => {
  const card = screen.getByText(title).closest("li");
  if (!card) throw new Error("no card");
  return card;
};
/** Przeciągnięcie karty myszą. */
export const drag = (title: string, target: HTMLElement) => {
  dragFrom(cardOf(title), target);
};
/** Przeciągnięcie zaznaczonego tekstu: przeglądarka pozwala na to na każdej karcie. */
export const dragText = (title: string, target: HTMLElement) => {
  dragFrom(screen.getByText(title), target);
};
function dragFrom(card: HTMLElement, target: HTMLElement) {
  // jsdom nie ma `DataTransfer`, więc wystarcza namiastka.
  const dataTransfer = { setData: () => undefined, effectAllowed: "", dropEffect: "" };
  fireEvent.dragStart(card, { dataTransfer });
  fireEvent.dragOver(target, { dataTransfer });
  fireEvent.drop(target, { dataTransfer });
  fireEvent.dragEnd(card, { dataTransfer });
}
