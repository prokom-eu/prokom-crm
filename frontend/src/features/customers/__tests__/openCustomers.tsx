import type { ReactNode } from "react";

import { render } from "@testing-library/react";

import { Providers } from "@/app/providers";
import { fakeApi } from "@/features/auth/__tests__/fakeApi";
import { ME } from "@/features/shell/__tests__/openShell";

export { button, fill, press } from "@/features/catalog/__tests__/openProducts";

export const CONSENT = {
  id: "z1",
  channel: "EMAIL",
  purpose: "REMINDERS",
  source: "IN_PERSON",
  text_version: "2026-12",
  given_for: "anna@example.test",
  given_at: "2026-12-01T09:00:00Z",
  withdrawn_at: null,
  ended_by_new_address: false,
};
export const ANNA = {
  id: "o1",
  first_name: "Anna",
  last_name: "Zmyślona",
  role: "właścicielka",
  phone: "+48600000000",
  email: "anna@example.test",
  is_main: true,
  consents: [CONSENT],
};
export const HOTEL = {
  id: "k1",
  version: 4,
  state: "ACTIVE",
  kind: "COMPANY",
  name: "Hotel Zmyślony",
  short_name: "",
  nip: "1234563218",
  regon: "",
  lines: ["BIZNES"],
  source: "IMPORT",
  how_to_talk: "",
  owner_id: ME.id,
  owner_name: "Paulina Próbna",
  referred_by: { id: "k8", name: "Karczma Próbna" },
  payer: { id: "k9", name: "Spółka Płacąca" },
  people: [ANNA],
  addresses: [
    { id: "a1", kind: "DELIVERY", street: "Próbna 1", postal_code: "34-700", city: "Rabka-Zdrój" },
  ],
  undoable_merge: null,
};
export const ROW = {
  id: "k1",
  kind: "COMPANY",
  name: "Hotel Zmyślony",
  city: "Rabka-Zdrój",
  lines: ["BIZNES"],
  owner_name: "Paulina Próbna",
};
export const PAIR = {
  id: "p1",
  reasons: ["NIP"],
  first: { id: "k1", name: "Hotel Zmyślony" },
  second: { id: "k2", name: "Hotel Zmyślony bis" },
};
export const SELLER = ["customers.view", "customers.edit"];
type Answers = Parameters<typeof fakeApi>[0];

export function open(element: ReactNode, answers: Answers, permissions = SELLER) {
  const api = fakeApi({
    "GET auth/me": { ...ME, permissions },
    "GET customers/duplicates": { pairs: [] },
    "GET customers/owners": { owners: [{ id: ME.id, name: "Paulina Próbna", lines: ["BIZNES"] }] },
    ...answers,
  });
  render(<Providers>{element}</Providers>);
  return api;
}
