import type { components } from "@/shared/api/schema";

type Schemas = components["schemas"];

export type Offer = Schemas["PublicOffer"];
export type Variant = Offer["variants"][number];
export type Line = Variant["lines"][number];

/** Co można powiedzieć osobie, która otworzyła link. */
export type OfferAnswer =
  | { kind: "offer"; offer: Offer }
  /** Bez dnia: klient sam odmówił, więc termin nic nie mówi. */
  | { kind: "expired"; validUntil: string | null; phone: string; hasNewer: boolean }
  | { kind: "unknown" }
  | { kind: "busy" }
  | { kind: "down" };

export function readAnswer(status: number, body: Offer | Schemas["Problem"]): OfferAnswer {
  if (status === 200 && "variants" in body) return { kind: "offer", offer: body };
  if (!("code" in body)) return { kind: "down" };
  if (status === 410) {
    return {
      kind: "expired",
      validUntil: body.valid_until ?? null,
      phone: body.phone ?? "",
      hasNewer: body.has_newer ?? false,
    };
  }
  if (status === 404) return { kind: "unknown" };
  return { kind: status === 429 ? "busy" : "down" };
}
