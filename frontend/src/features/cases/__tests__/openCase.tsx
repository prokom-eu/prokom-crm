import { open } from "@/features/customers/__tests__/openCustomers";
import { ME } from "@/features/shell/__tests__/openShell";

import type { Case } from "../api";
import { CaseScreen } from "../components/CaseScreen";
import { CHOICES, HOTEL } from "./openCases";

export { button, press } from "@/features/catalog/__tests__/openProducts";

export const CARD = "GET cases/c1";
export const LEADER = ["cases.view", "cases.edit", "customers.view", "tasks.view", "tasks.edit"];
export const OPENED: Case = {
  row: HOTEL,
  description: "Zasięg w pokojach na piętrze",
  source: "PHONE",
  confirmed: [],
  has_hidden_customer: false,
  reported_at: "2026-12-15T09:00:00Z",
  closed_at: null,
  reason: "",
  why: "",
  may_give: true,
};
export const CLOSED: Case = {
  ...OPENED,
  row: { ...HOTEL, state: "LOST" },
  closed_at: "2026-12-29T09:00:00Z",
  reason: "za drogo",
  why: "Wybrali tańszy sprzęt",
};
export const REASONS = [
  { id: "r1", outcome: "WON", name: "dobra opieka" },
  { id: "r2", outcome: "LOST", name: "za drogo" },
];
export const OWNERS = {
  owners: [
    { id: ME.id, name: "Paulina Próbna", lines: ["BIZNES"] },
    { id: "2", name: "Jan Próbny", lines: ["BIZNES", "SOFTWARE"] },
    { id: "3", name: "Ewa Zmyślona", lines: ["SOFTWARE"] },
  ],
};
export const NO_WORK = { tasks: [], promises: [], has_more: false };

export const openCase = (answers: Parameters<typeof open>[1] = {}, permissions = LEADER) =>
  open(
    <CaseScreen id="c1" />,
    {
      [CARD]: OPENED,
      "GET cases/choices": { ...CHOICES, reasons: REASONS },
      "GET cases/owners": OWNERS,
      "GET tasks/cases/c1": NO_WORK,
      "GET tasks/cases/c1/comments": { comments: [], has_more: false },
      ...answers,
    },
    permissions,
  );
