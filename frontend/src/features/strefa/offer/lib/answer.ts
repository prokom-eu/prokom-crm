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
  // Inne 404 znaczy, że oferty są wyłączone albo adres API jest zły: link klienta jest dobry.
  if (body.code === "offer_link_unknown") return { kind: "unknown" };
  return { kind: status === 429 ? "busy" : "down" };
}
