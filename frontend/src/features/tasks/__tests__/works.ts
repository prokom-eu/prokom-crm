import { ME } from "@/features/shell/__tests__/openShell";

export const TASK = {
  id: "t1",
  version: 1,
  title: "Zamówić anteny",
  assignee_id: "2",
  assignee_name: "Jan Próbny",
  due_at: "2099-01-08T09:00:00Z",
  done_at: null,
  origin: "PERSON",
  case: { id: "c1", number: "S/2026/00001", title: "Zasięg" },
  customer: null,
  has_hidden_customer: false,
};
export const PROMISE = {
  id: "p1",
  text: "Oddzwonię w środę",
  promised_by: ME.id,
  promised_by_name: "Paulina Próbna",
  due_at: "2020-01-08T09:00:00Z",
  kept_at: null,
  contact_id: null,
  case: TASK.case,
  customer: null,
  has_hidden_customer: false,
};
