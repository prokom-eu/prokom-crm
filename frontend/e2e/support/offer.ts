import { randomUUID } from "node:crypto";

import { type APIRequestContext, expect } from "@playwright/test";

import type { components } from "../../src/shared/api/schema";
import { inDays } from "./case";

type Schemas = components["schemas"];
type Line = Schemas["LineWritten"];

interface Wanted {
  line?: "BIZNES" | "SKLEPY";
  customerId?: string;
  content?: Partial<Schemas["ContentWritten"]>;
}

/** Wysyła zmyśloną szybką ofertę i oddaje ścieżkę, pod którą otwiera ją klient. */
export async function sentOffer(api: APIRequestContext, wanted: Wanted = {}): Promise<string> {
  const { line = "BIZNES", customerId, content } = wanted;
  const { id: case_id } = await send<Schemas["Added"]>(api, "post", "cases", {
    line,
    kind: "SALE",
    case: { title: "Sprawa do próby", ...(customerId ? { customer_id: customerId } : {}) },
  });
  const { id } = await send<Schemas["Added"]>(api, "post", "offers", { case_id, kind: "QUICK" });
  const answer = await api.get(`/api/v1/offers/${id}`);
  const { content: empty } = (await answer.json()) as Schemas["Offer"];
  await send(api, "put", `offers/${id}`, {
    version: 1,
    content: {
      layout: "SET",
      basis: "NET",
      issuer_id: empty.issuer_id,
      valid_until: inDays(14).slice(0, 10),
      blocks: ["CUSTOMER", "INTRO", "TERMS", "SUMMARY", "HOW_TO_ORDER", "CONTACT"],
      intro: "",
      terms: "",
      cheaper_way: "",
      variants: [{ name: "", lines: [priced("Kamera ćwiczebna", "100.00")] }],
      ...content,
    },
  });
  await send(api, "post", `offers/${id}/sent`, { version: 2 });
  const link = await send<Schemas["Link"]>(api, "post", `offers/${id}/versions/1/link`, {});
  return new URL(link.address).pathname;
}

export const priced = (name: string, unit_price: string, more: Partial<Line> = {}): Line => ({
  kind: "PRODUCT",
  name,
  description: "",
  unit: "szt.",
  vat_rate: "23",
  quantity: "1",
  unit_price,
  entered_as: "NET",
  discount_percent: "0",
  ...more,
});

/** Opis bez ceny. */
export const note = (name: string): Line =>
  priced(name, "0", {
    kind: "TEXT",
    unit: "",
    quantity: null,
    unit_price: null,
    entered_as: null,
  });

async function send<Answer>(
  api: APIRequestContext,
  method: "post" | "put",
  path: string,
  data: object,
): Promise<Answer> {
  const { cookies } = await api.storageState();
  const token = cookies.find((cookie) => cookie.name === "csrftoken")?.value ?? "";
  const answer = await api[method](`/api/v1/${path}`, {
    data,
    headers: { "X-CSRFToken": token, "Idempotency-Key": randomUUID() },
  });
  // why: bez treści odpowiedzi, bo może w niej być link, a wynik testu trafia do logów.
  expect(answer.ok(), `${path}: ${String(answer.status())}`).toBe(true);
  return (await answer.json()) as Answer;
}
